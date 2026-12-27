# The PIMOS file system, on a disk of PIM/m's own

OURS (2026-12-27), a new program in KL1 from two documents. The original
is lost: the PIMOS 3.6 release holds neither its source nor a server of
that name (`docs/icot_databases.md` 6.4).

- **Paper**: Itoh, Chikayama, Mori, Sato, Kato, Sato, "The Design of the
  PIMOS File System", FGCS'92 vol. 1 pp. 278-285.
- **TM-1254**: Mori, "PIMOSファイルシステムのディレクトリ管理方式" (Directory
  management of the PIMOS file system), March 1993, 13 pages, read from
  the page images of `docs/nonlocal/lit/trtm/tm1254.pdf`.
- **HELD client**: Kappa-P's `io_pimos.kl1` (`kappa-p.tar.Z`), written for
  this file system's version 0.5: the service's name `pimos_file`,
  `create(LVN, FileNo, Mode, St)`, `open(LVN, FileNo, R)`, and a file's
  `read`, `write`, `file_size` and `sync` with byte offsets.

It runs under PIMOS: the disk is reached through PIMOS's held SCSI server
(`scsi_request`, `bios/scsi/DAM.kl1`), the service is registered with
PIMOS's resource manager, and a program asks for it at the general
request device. The disk itself is an image file (`ref/pimm/
scsi_targets.py`, of cloud/missing-storage).

    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/shell_check.py \
        --n 4 --case pfs --case pfs2 --case pfskappa
    python3 ref/pimosfs/pfs_check.py IMAGE       # a volume, read without KL1

By hand: start `ref/native/demo.py none --shell --n 4 --user super_pimos
--disk fs.img,blocks=8192` with `--file` for each module below, compile
them into the package `work`, then type `work::pfs:go &`. `pfst:one(M, R)`
sends one request, for example `pfst:one({format,2,0,{3,512,64,64}},R)`,
`pfst:one({mount,r,2,0},R)`, `pfst:one({list,">"},R)`.

| File | What it is |
|---|---|
| `pfsd.kl1` | the disk; the free block maps, buddy division (paper 4.5) |
| `pfsl.kl1` | the log manager: `update(Terms, ^Status)`, recovery (paper 4.4; TM-1254 4.7) |
| `pfsv.kl1` | a volume's server: directories, file records, blocks (TM-1254 3.2, 4.2-4.6) |
| `pfsc.kl1` | the data cache, state for state (paper 4.2); the directory cache (TM-1254 4.5.1) |
| `pfs.kl1` | the service: volumes, links between them, path names, rights, open files |
| `pfst.kl1`, `pfsk.kl1` | the test goals; Kappa-P's client |
| `pfs_check.py` | the disk's layout written a second time, in Python: checks a volume, and every stop on the way to it |

## What is printed, and followed

- One server a logical volume, on the processor that has the disk; caches
  on every node. Unix semantics: a write is seen by every node at once.
- The data cache's states I, EC, EM, SM, SU, WD, WED, WE and their
  transitions (figures 1 and 2), the pointer to the data passed between
  clients, the overlaps of messages that the temporary states allow for.
- The log: the after-images of all the blocks of one modification, the
  last one flagged; log and block generations (24 bits); an area in each
  cylinder group, the one where the heads are written; room made for the
  next log; recovery by the first decreasing point.
- Two block sizes, a file or directory moving from a small to a large
  one; a large block halved and halved again; the maps in memory and the
  two-step allocation, so a mount after a failure scavenges nothing.
- The file record, the directory block and the directory record (tables
  1 to 3), `.` and `..`, the length limit of a name; adding a member
  (the 30% rule) and removing one (the last block moved into the empty
  one); `write_manager_file`, `write_directory`, `invalidate_directory`.
- The requests: create, mkdir, open, list, link, unlink, rmdir, move,
  attributes, change_owner, change_group, change_permission, change_time.
- Volume links: a volume's root on a directory of another; the last one
  linked is seen; no dismount with one linked below.
- A data file without a name goes when its last user closes it.

## Ours

- Sizes: disk blocks of 512 bytes, small blocks of 1,024, large of 4,096
  (Kappa-P's page); the superblock; where things stand in a group.
- The header's 32 bits: end 1, directory block 1, log generation 6, block
  generation 24. INFERENCE: the documents give its length, 4 bytes, and
  its contents, and 24.
- A directory block takes its directory's record's block generation (the
  record is logged with it every time), not a count of its own. So a file
  number used again is always newer than what is left in the logs, and
  the "original not yet valid" bit of TM-1254 4.7 is not needed: it is
  always 0.
- One server process where TM-1254 figure 2 has several; every directory
  used stays in memory (no upper limit on directory processes).
- Path names `>a>b`; the arguments of the requests; the errors' names; the
  caches' sizes (64 names, 16 blocks a node); the root's file number the
  last of the first group, so that numbers a user chooses (Kappa-P's
  start at 0) are free.

## Not done

- Mirrored disks (named in Kappa-P's paper, described nowhere).
- The invalidation of the oldest block after 2^23 changes of one block.
- A block that memory had set aside at a failure stays "used" on the
  map: the documents accept it, and have no tool to get it back.
- Volumes on several processors at once: this machine has one SCSI port.
- A write to a file past what its directory's 128 blocks hold does not
  arise, but a directory holds at most 128 blocks (its record's direct
  map); more is refused, `directory_full`.

## Checked

`shell_check.py` cases, N = 4: `pfs` (19 checks), `pfs2` (18), `pfskappa`
(21); each ends with collections on every node, by which PIMOS reports
any stream left open. `pfs` also stops the disk after every write of the
session, and inside every write to a log, some 1,500 stops: each time the
volume recovered must be sound, and only a whole log write may change
what it holds. `pfs2` has the KL1 code recover two disks cut inside and
after one update.

Injections, OBSERVED (2026-12-27, N = 4, each in a private copy):

| Planted | Caught by |
|---|---|
| `nobump`: the table keeps a record's old block generation (the first version's own bug) | pfs: the image and the stops |
| `endall`: every log block ends a modification | pfs: the stops, half an update |
| `noroom`: newest blocks not copied before their log is overwritten | pfs: the image, 13 directories and names lost |
| `onestep`: blocks held in memory stay free on the disk's map | pfs: the stops |
| `noend`: the block processes not ended at a dismount | pfs: PIMOS aborts the service at the collection |
| `shareem`: a sharer keeps the exclusive state | pfs: race |
| `noinv`: an invalidated name stays cached | pfs: tree, less, names |
| `oldest`: recovery keeps the oldest log block | pfs2: counts, the image |
| `nocut`: the incomplete modification kept | pfs2: a name without a file |
| `nounite`: a freed block not united with its buddy | pfs2: full |
| `anyone`: every user has every right | pfs2: perm |
