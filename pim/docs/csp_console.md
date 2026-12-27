# A console for PIM/m (2026-12-27)

`psi/csp_console.py` stands in for the PIM/m console processor's
operator side. The real program and its manual are lost
(`environment_audit.md` §8.3); this is OURS, built on what is held and
printed, each part labelled in the file's header.

    M5_CACHE=slim.pkl pypy3 psi/csp_console.py --pes 2
    $ panel start 200
    $ boot

## Sources

| What | Source | Label |
|---|---|---|
| Commands, shortest spellings, argument counts, qualifiers | `pimmcsp.ptf` `csp_command_table` | HELD, read at run time |
| `HElp` texts | `csp_help_command` | HELD |
| Panel and menu labels, error lines, `(\6s) \s \s` | `csp_boot_menu`, `csp_console_break_menu`, `csp_command_processor`, `csp_halt_messages` | HELD |
| The panel's values; `STEp/KL1`, `h_meter` | `SYSTEM.DIR/boot.init`, `usercom.init` | HELD |
| `IMPl`, `IPL` | the held CSP's `impl/1` and `ipl/1` run (`csp_impl.py`, `csp_ipl.py`) | HELD code, OURS machine |
| `PE00(00) @ DC> (  INTo) 00 00000007` | `e-sysman.tex` 103-112 | PRINTED |
| `PE@command`, default PEs, a window per PE, nested command files, the status panel, one PE's stop stopping all | TM-671 | PRINTED |
| The maintenance path: six steps, the Refuge Stack, a broadcast write | TM-1213 | PRINTED; the counts OURS |
| The menus typed instead of clicked, their layout, all lines marked `(OURS)` | | OURS |

The held table and the held help texts disagree on the shortest spelling
of `set`, `netclear`, `music` and `mpd`; the console follows the table.
Two names have no help text: `step` and `time`.

## What runs

- `BOot` follows the panel: `IMPL` and `IPL` by the held CSP, each
  compared with the file it loads, then `GO/PIMos`. PIMOS boots to its
  login service on N PEs, and its lines have the manual's form.
- Registers and KL1 memory: shown, changed, ranges, `+` and `++`,
  `Set/Display` at every stop.
- KL1-B level: `STEp/KL1`, and breaks on an address, an operation, a
  register or a memory word (`CSBreak`). KL1 level: `SPY/ADd`,
  `INSpector` (goals waiting and ready).
- `STATe`, `STATe/Display` (the status panel), `PE`, `SPlit`, `JOin`,
  `COMMand`, `PARameter echo`, `ATom`, `Version`, `HElp`.

Refused by name: commands on microinstructions (`ref/pimm` has none), and
those whose help says Multi-PSI only.

## Limits

- The machine `GO` starts is the linked checkpoint, not the image `IPL`
  has just placed: linking takes 15-25 minutes and a 64 GB machine
  (`MULTICORE.md`). OURS.
- `boot.init` starts at `20c`, where the held CSP sends no boot goal; the
  help text gives `200` for the Pseudo Multi-PSI, where it does
  (`psi/csp_after_start.py`). Here either starts PIMOS.
- `boot.init`'s `pimm_patch.com` is not held, so it is not applied.
- `GO` returns when the machine has nothing left to do or stops; the PEs
  then count as running until `^C`.
- PIMOS's own predicates are shown as `$ATOM:XXXX`, the form the held
  help gives for an atom missing from the CSP's symbol table.

Checked by `psi/test_csp_console.py` (its header lists the injections);
`--boot` needs the slim checkpoint.
