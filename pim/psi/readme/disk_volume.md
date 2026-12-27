# Disk volumes and floppies in image files (2026-12-27)

SIMPOS's physical disk layer and its floppy files, as options. By default
nothing changes: SIMPOS's files stay in a host directory
([`simpos_disk.md`](simpos_disk.md)), there is no floppy drive, and
Kappa-II's disk units live in memory.

**No SIMPOS disk or floppy is held, and no report prints a byte layout.**
The images made here could not be read by a PSI, nor a PSI's by this code.

## The volume (`simpos_volume.py`)

    tools/simpos_live.py live --disk my.img        SIMPOS on a volume (made if absent, 38 MB)
    python3 -I psi/simpos_volume.py import my.img ~/simpos-disk
    python3 -I psi/simpos_volume.py ls | check | expunge my.img
    python3 -I psi/simpos_volume.py get my.img '>sys>user>pmpsi>a.esp.3'

| Part | Source |
|---|---|
| 1 KB pages, blocks of four; the free maps written at close | PROSE, TR-524 PDF p9-10 |
| the system core: label, file file, free-block map, free record map, root directory | PROSE TRANSLATION, IPSJ 7G-2 (SIMPOS versions 4 and 5) |
| a file's record: half attributes, half block numbers, then map records; directories of records that name a record number | 7G-2 |
| the file file's first record describes itself | PRINTED, TR-059 Fig. 2.2 |
| delete, undelete, expunge | NAMED, TR-524 Table 3 |
| 38 MB | PROSE TRANSLATION, TM-146 PDF p27 |
| every offset, width and limit (56-character names, about 12,000 files) | OURS |

TR-059 (1984) describes an older design, regions with multi-level page
tables; the two cannot be combined, and the later one is followed.

**The host directory stays the default** (owner, 2026-12-27, "Do
recommended"): files can be dropped into it and read directly. Also,
the image is not the default because it does not pass every existing disk
test. `test_simpos_disk.py` has six: `placed_byte_equal` uses no disk;
the CHAL, stand-in and purge sessions pass on an image, unchanged; the other
two use what an image lacks (host files dropped in without a version, and
host paths in the list of files written). `test_disk_image.py` checks
the second's rule, each version written once, in its own way.

Not made: the boot region's contents, volume compaction (7G-2), multi-user
use of one image.

## Kappa-II's raw disk

`disk_unit` and its requests were already stood in (`kappa2_esp/disk.esp`).
`KAPPA2_DISK=raw.img` now keeps their pages in a file, and the units are
there in the next session. The whole Kappa-II session (`test_kappa2.py`)
passes on one. What is inside a unit is Kappa-II's own format, written by
its held code; the table of units on page 0 is OURS.

## Floppies (`floppy.py`)

    python3 -I psi/floppy.py new a.img BCK001
    tools/simpos_live.py live --floppy a.img       drive 0; a second --floppy is drive 1
    python3 -I psi/floppy.py ls a.img

`fdd_volume`, `fdd_volume_utility`, `fdd_binary_file` and
`fdd_binary_file_tap`: every selector is one a held program sends or
TM-388 prints; the bodies are OURS.

INFERENCE, the format: the held callers count 256-byte sectors, 6-character
volume ids, 17-character names and 71 files. Those are together the numbers
of the double-sided double-density 8-inch interchange floppy, whose index
cylinder has room for 19 + 52 = 71 file labels. So an image has that
layout. **The positions of the fields in the labels were written from
memory and are not checked**: ECMA-58 and IBM's GA21-9182 were out of reach
of the session that wrote this, and again on a second try the same day (both
hosts, ecma-international.org and a bitsavers mirror, are outside its
network settings). The owner wants this checked (2026-12-27). What to
change is `VOL1`, `HDR1` and `address` in `floppy.py`, and
`test_floppy.py`'s Image test.

`test_floppy.py` runs held code unchanged: cil's installer clauses write
and read `INFO`; Kappa-II's backup class saves 1,000 pages over five
floppies and restores them, asking for the next floppy and refusing one
out of order.

Not made: `file_utility` compress and its reverse, and copy with lists
(cil's file copies; the compressed form is unknown), `fdd_multi_volume`
(GOG names it once), the file manipulator's `copy to fdd`, and changing a
floppy while the live SIMPOS runs. The font editor's FLOPPY needs nothing:
its manual says the command is "not implemented" (TM-112 PDF p21-22, B.2.3)
and it already answers so ([`font_editor.md`](font_editor.md)).
