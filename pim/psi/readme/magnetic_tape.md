# The magnetic tape system and its manipulator (REC-S17)

Built 2026-12-27. SIMPOS's own classes and program are lost. What is held is a
paragraph, one screen, and Kappa-II's calls.

Files: `psi/magtape.py` (the tape image, the labels, the models),
`psi/standin/mt_utility.esp` and `mt_utility_window.esp` (the manipulator), the
tape classes (`psi/standin/tape_device.esp` lists them), `psi/test_magtape.py`
(17 tests), `tools/injections/magtape.json` (18).

    python3 -I psi/magtape.py run [--png DIR]     the drive (screens magnetic_tape_*.png)
    python3 -I psi/magtape.py list IMAGE          the labels of a tape image
    python3 -I psi/magtape.py extract IMAGE N     its Nth file
    tools/simpos.sh --tape FILE.tap               live: the tape on the drive

Live, the system menu's `MT utility` opens it. FILE need not exist: `initialize
volume` makes it. Without `--tape` it answers `no tape is mounted`.

## Sources

| Source | What it gives | Grade |
|---|---|---|
| ESP manual, `overview-e.tex` 1264-1268 | tape files "in the ANSI/JIS standard format and non-standard formats without labels"; disk files stored and read; data exchanged with other models | PROSE |
| the same, 1437-1440 | the manipulator initializes tapes, saves disk files and restores them; I/O for cartridge tape (CMT) | PROSE |
| IPSJ 36239 p7 (`notes/ipsj.md`) | the window `mt_utility_window/3`, the menu `tape menu` and its seven items | SCREENSHOT |
| Kappa-II, IFS No.12: `kappa2/utility/tgt/TGTSMT.ESP`, `bck/BCKFIF.ESP` 844-1310 | the tape classes' names, selectors and argument orders, with limits (volume 6, owner 14, file name 17; a variable-length block 4 bytes over its record; ASCII or EBCDIC labels) | HELD usage |
| Kappa-II, `tgt/TGTUSER.ESP` 329-368 | the window ` volume  definition ` | HELD (Kappa's, used by analogy) |

All held archives were searched by content for tape code (2026-12-27): only
Kappa-II calls it. No SIMPOS tape code or PSI tape image is held. IPSJ 36239 was
read from our notes: its PDF is not in a clone, and the site was out of reach.

## What is ours

| Point | Choice | Label |
|---|---|---|
| the labels' field places | VOL1, HDR1, HDR2, UHL1.., EOF1, EOF2 as ANSI X3.27 / JIS X 0601 / ECMA-13, written from general knowledge: no copy of the standard is held | INFERENCE |
| in them | system code `SIMPOS`; the pathname in UHL1..; the code and exact length in HDR2's 35 free characters | OURS |
| the image | SIMH's `.tap`, which other tools read | OURS |
| `initialize volume` | Kappa's window, then a yes/no question | INFERENCE |
| `save to MT` | a pathname, `*` any characters; after the last file | INFERENCE |
| `restore from MT` | a number or a name, then a place (RETURN: its own); a new version | INFERENCE |
| `attribute` | label (standard, none), code (JIS 16 bit, JIS 7 bit), block length | INFERENCE |
| JIS 16 bit / 7 bit | the file's words as they are / a line a record in ISO-2022-JP, for other models | OURS |
| the system-menu item `MT utility` | the ESP manual says the manipulators are in the system menu; the words are simpos.wmv's, of the file manipulator's `top menu` | INFERENCE |
| every message | | OURS |

EBCDIC is code page 037, and a text with kanji is refused there.

## Checked against held code

`test_magtape.py HeldKappa` runs `kappaBCK_as_mt_file_interface` as ICOT
compiled it (the held `kappa.ptf`) on these classes: a volume initialized, a file
of two pages written, then read back, equal, with `at_eof` and `at_eov` where
Kappa asks for them.

## Not built

- A file going on in another volume (`tape_multi_volume`): an image has no end,
  so none does. Reading a part of such a file is refused.
- The package `cmt` (`cmt_device`, `cmt_file`, `cmt_volume`, `cmt_multi_volume`),
  the cartridge's own classes, HELD as usage in BCKFIF.ESP with the same
  selectors.
- The file manipulator's `top menu` (`mount volume`, ..., `MT utility`): what
  opens it is not shown.
