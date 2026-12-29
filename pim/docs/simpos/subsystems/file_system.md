# The SIMPOS file system: every piece of evidence, one page

Written 2026-12-14 for the owner's question "have we searched for everything
on the file system?" (an exhaustive search; where nothing is found, the fill
is INFERENCE and says so). Docs only: no code was changed for this page.

**Grades.** HELD = held code (ESP source in an archive, or a compiled `.ptf`
cell) shows it; PRINTED = a figure, table or program text in a held report;
PROSE = the running text of a held report; SCREENSHOT = a screen photograph
in a held report; INFERENCE = ours, with the reasoning given. TRANSLATION
marks a fact read from Japanese. Citations are `<report> PDF p<N>`, with the
printed folio as `f<N>` where it differs. Folio offsets, checked on page
images: TR-059 f = PDF − 2 (p9 = f7); TR-524 f = PDF − 1 (p9 = f8, p16 =
f15, p17 = f16, p36 = f35); TR-180 f = PDF − 1 (p12 = f11).

**How each page was read.** On the page image: TR-524 PDF p9, p13 (Fig. 3),
p16, p17, p33, p36 (Table 3); TR-059 p9; TR-180 p7, p9, p12, p13; TM-388
p21; and, by the subagent that read them (its report, 2026-12-14), every
page cited from 7G-2, 4D-11, 4E-9, 36239, TM-065/061, TR-055/056/057,
TR-283, TM-401, TM-181, TM-143, TM-146, TM-785/786, 84jJ06 and Giho 9106
(the Giho p82 disk-count line and TR-056 p29 excepted). All other cites
(the rest of TR-059 and TR-524, TR-180's prose, TM-985) were read from the
OCR (macOS Vision, plus tesseract and NDLOCR for the held corpus: one
reading is a lead, two agreeing engines a reading); TR-059 and TR-524 are
clean typescript and their OCR is reliable for prose, but a selector or
number cited only from OCR should be checked on the image before a
stand-in depends on it. "(OCR)" marks the ones known to be doubtful.

**Already in the repo, verified here and not repeated:** the docstrings of
`psi/simpos_fs.py` (the boot-route tree) and `psi/simpos_files.py` (the
stand-in models and their labels); `psi/readme/simpos_fs_classes.md` (TR-524
App. A, the nine binary-file classes, now ESP stand-ins);
`notes/ipsj.md` "OTHER" (paths `node::>sys>user>name>file.ext.version`,
4 KB blocks, the "file file", 7G-2, the file manipulator popup and MT
utility menu of 36239, the file-server requests of 4D-11, NETCP);
`docs/simpos/required/pathnames.tsv`; `shell.md` §4 (logical names);
`librarian.md` §3.8 (file names: ident 1-44 characters, type 0-10,
illegal `> * ? :` and space, HELD-SOURCE CESP copy) and its `fdd_volume`
rows; `layers/FORMATS.md` §6; `psi/standin/file_manipulator.esp` header
(the manipulator's screens).

## 0. The answer, short

- **Searched:** every held PDF by OCR (`ocr_grep` over 1,677 PDFs for
  file system / ファイル / volume / ボリューム / directory / ディレクトリ /
  pathname / file server / floppy / フロッピ / 磁気テープ / binary_file /
  file manipulator), with the hits read on the page image (§1); every held
  archive member by content (364 archives, 3,018 ESP members; 21 compiled
  packages read, the 5 with no held source counted; §3); the web (IPSJ, CiNii Research, NDL Search, J-STAGE, the ICOT
  index; §5).
- **Not searched before and now read:** TR-059 (the 1984 file-system
  report, held but unread), TR-180 (the 1986 shared file system, fetched
  2026-12-14, the report TR-524 misnumbers "TR-108"), IPSJ 7G-2 in full
  (the on-disk layout), TM-401, TR-283, TM-065/061's printed `file` class,
  Mitsubishi Giho 9106 (PSI/UX), TM-146, TM-985, Yoshida's 1991 journal
  paper.
- **Still not held:** the SIMPOS I/O programming manual 「SIMPOSプログラミング
  説明書(II) 入出力編」, the IPSJ 29th-convention (1984) file-subsystem
  paper (4E-8, 1984), any disk image (§5).
- **Selector gap (§3):** 180 typed rows (2,948 call sites) in held code; 103
  rows (322 sites) have no stand-in or model, 1 row is ambiguous; 172
  untyped rows (1,695 sites), 113 of them (456 sites) unmatched.

## 1. Sources read for this page

| Source | Year | What it is | Read |
|---|---|---|---|
| TR-059 Hattori, Yokoi, "The Concepts and Facilities of SIMPOS File System" | 1984-04 | the first design | whole, OCR; p6-9, p30 on the image |
| TR-055, TR-056, TR-057 (SIMPOS, supervisor, overall design) | 1984 | file-system sections | TR-055 p16-17, TR-056 p26-29, TR-057 p6 |
| TM-065 / TM-061 (OS for PSI, English / Japanese) | 1984 | prints class `file` and `binary_file` | TM-065 p12-14, TM-061 p6-8 |
| 84jJ06, TM-079 (FGCS'84 R&D report, ICOT overview) | 1984 | file subsystem summary; reference list | 84jJ06 p3, p9; TM-079 p12-13 (OCR) |
| TM-143, TM-146 (SIMPOS; ESP programming hints) | 1985 | development route; standard devices | TM-143 p7; TM-146 p27 |
| **TR-180** 真野, 斎藤, 小松, 吉田, 近山, 並列オブジェクト指向による大規模システムの実現 -SIMPOS共有ファイル・システムの開発- | 1986-05 | the 1986 redesign: class diagrams, open-mode table, code size, examples | whole (Vision OCR); p7, p9, p12 on the image. NEW: fetched 2026-12-14 |
| TM-181, TM-229 = IPSJ 36239 (SIMPOS programming environment) | 1986 | manipulator screenshot, remote file functions | TM-181 p4; 36239 p8 |
| IPSJ 114016 (4D-11), 114011, 114013, 115248 (4E-9, 1988) | 1986-88 | file transfer, network, FTP | whole |
| TR-283 Yoshida, "Remote Object Accessing Mechanism in SIMPOS" | 1987-07 | the global file system, Table 3 timings | p10, p18 |
| TM-401 東 et al., PSIのネットワークシステム概要 | 1987-10 | the 1987 file manipulator's functions, passwords | p8, p10-11 |
| **TR-524** Yoshida, "The SIMPOS Distributed File System" | 1989-11 | the as-built system | whole (OCR); p9, p16, p33, p36 on the image |
| TM-785, TM-786 (graphics tool install, online SIMPOS query) | 1989 | file use by applications | TM-785 p21-27; TM-786 p11-12 |
| IPSJ 118591 (7G-2) 加藤, 佐藤, SIMPOSボリューム・コンパクション | 1990 | **the on-disk layout** (versions 4, 5) | whole |
| TM-985 平田, ディスク節約週間 | 1990-12 | names Fileman, a PSI file shell | p2-3. NEW: fetched 2026-12-14 |
| Yoshida, "Remote Object Access Mechanism", J. Inf. Proc. 14(1) (IPSJ 59715) | 1991 | the GFS over the LFS | §6 p53-54 (tesseract OCR). NEW: fetched 2026-12-14 |
| Mitsubishi Denki Giho 65(6) 9106 (PSI/UX) | 1991 | the SIMPOS volume on UNIX | p82-86 |
| FGCS'92 92ePOSP-2 (PIMOS file system), TM-1254 (PIMOS directories) | 1992-93 | PIMOS, not SIMPOS: out of scope, named for contrast | titles only |

Residual OCR hits, triaged: TM-388 (ESP Guide) has the floppy example
added in §2.1 and nothing else on files; TM-066 (the font-editor port)
prints Lisp Machine `FS:` pathname calls, not SIMPOS; TR-064 is the
relational database machine's directory; TM-125 names the file system as
one of three medium subsystems, nothing more; TM-100 (the supervisor's
construction) has no file-system hit; TM-958, TM-945, TM-720, TM-883,
TM-884 (PDSS / PIMOS manuals), TM-1254 and FGCS'92 POSP-2 (PIMOS's file
system) are out of scope.

Sources with nothing new: IPSJ 114011, 114013; TR-061; TM-225; TM-134;
TM-112, TM-115 (already `notes/tm115.md`); TM-229 (= 36239); the AITEC
Museum slides (86jSLD18 and 86jSLD14 are Kappa; 90jSLD02 is PIMOS's file
system; 86jSLD03 only names the file server); the Kusalik UBC TR-84-21
"The File System of a Logic Operating System" (a Concurrent Prolog file
system that cites SIMPOS only in passing; downloaded to scratch, not kept).

## 2. The facts, by era

The file system was redesigned three times (TR-524 PDF p4-5, f3-4, PROSE):
1984 a semaphore-based local file system; 1985-86 a "dynamic-object" shared
local file system (TR-180); 1986 protection by passwords and capabilities;
1987 the distributed file system on ROAM (in operation from summer 1987,
TCP/IP added spring 1989). **The held programs are late (1987-92), so where
eras disagree the late era wins for the stand-ins.** Disagreements are
flagged ⚠.

### 2.1 Disks, devices and volumes

| Fact | Grade, cite |
|---|---|
| A standard PSI has two 38 MB fixed disks, two floppy drives and MT; "all are operated by methods the file subsystem provides" | PROSE TRANSLATION, TM-146 PDF p27 (f23), Nov 1985 |
| A disk device is a `disk` object (kernel device management); a `volume` object manages a disk volume: `:mount(Volume, Disk)`, `:dismount(Volume)`, `:allocate(Volume, Page)`, `:deallocate(Volume, Page)`; direct page access only, used only by the file manager | PROSE + PRINTED selectors, TR-059 PDF p6-8 (f4-6) |
| Each volume holds, in a fixed area, a volume descriptor: volume id, VTOC, root directory file, free page pool. Mounting reads it | PROSE, TR-059 PDF p6 (f4) (this is TR-059, not TR-524 as `layers/FORMATS.md` §6 had it) |
| The VTOC is the "file file": an instance file of file objects whose first entry describes itself (Fig. 2.1, 2.2) | PRINTED, TR-059 PDF p7-8 (f5-6) |
| `:link(Volume, ">disk1>volume1")` grafts a volume's root directory file into the system directory tree | PRINTED, TR-059 PDF p27 (f25) |
| Multi-volume files are not supported | PROSE, TR-059 PDF p8 (f6) |
| A system disk has a boot region holding CSP programs, PSI firmware and the IPL; the file system gives access to it so they can be updated from SIMPOS | PROSE, TR-059 PDF p32-33 (f30-31) |
| "Floppy files are defined to have only a limited part of the facilities of files" | PROSE, TR-059 PDF p32 (f30) |
| A disk volume is partitioned into **1 KB pages**, allocated in **blocks of four pages**; one page per block originally, changed because about 50% of files on most PSIs are under 4 KB (footnote 3) | PROSE, TR-524 PDF p9 (f8) (`FORMATS.md` §6 called the 1 KB page INFERENCE; it is printed) |
| Disk I/O goes through a fixed partition of the I/O bus memory, an LRU cache run by the disk handler; the i-node table and free-block map are kept in memory and written to the cache at each close, then the whole cache is written back ("on-close writing policy") | PROSE, TR-524 PDF p9-10 (f8-9) |
| The SIMPOS disk handler places consecutive block numbers on the same or an adjacent cylinder | PROSE TRANSLATION, 7G-2 p2 |
| `class volume` inherits `as_volume`, `device_port`, `as_global_object`, `with_external_port`, `with_disk_volume_utility`; it **is** the channel to the disk handler (inherits `device_port`, not a reference to it) | PRINTED TR-180 PDF p12 (f11) App. 1 (h); PROSE p9 (f8) ex. 7-2 |
| PSI/UX (1991): the SIMPOS volume is one partition of the UNIX disk, separate from the UNIX volume; SIMPOS's disk handler sends over a logical channel to a UNIX "SIMPOS file server" process that writes the partition with system calls; the disk cache stays in SIMPOS memory | PRINTED Fig. 6 + PROSE TRANSLATION, Giho 9106 PDF p84-86 |
| PSI/UX hardware: model 350, 200 MB disk and a 3.5" 1 MB / 1.4 MB floppy; model 400, 320 MB and 1 MB; both a 155 MB cassette MT | PRINTED Table 1, Giho 9106 PDF p83 |
| HELD floppy interface: `:create(#fdd_volume,V)`, `:mount(V, DeviceDir, Unit)` with `DeviceDir` from `>device>fdd1`, `:link(V, ">fd0")`, `:dismount(V)`, `:get_sub_info(V, {_,_,FileCount,FreeSectors,_})` (256-byte sectors), `:file_names/2`, `:get_physical_units(#fdd_volume, Units)`, `:initialize(#fdd_volume_utility, Unit, VolumeId)` | HELD-SOURCE, `librarian.md` table; kappa2 `utility/bck/BCKCMN.ESP`, `BCKFIF.ESP`; cil `src/ms_ist.esp` |
| HELD raw disk interface (used by Kappa-II's own file manager, not by SIMPOS's): `:get(#disk_unit, Disk, VolName)`, `:create(#disk_unit, DK, VolumeName, StartPage, SetPage)`, `:get_free_map_with_unit(#disk_unit, FreeAreas)`, `:take(#disk_io_request, Req, Command, Buffer, Unit, Page, 0)`, `:take(#disk_io_message, Msg)` | HELD-SOURCE, kappa2 `kernel/flm/VOL1.ESP:53-167`, `FILEM1.ESP:367`, `utility/lvm/LVM.ESP:110, 589` |
| Kappa-II's own volume format on a SIMPOS raw area (an analogue, NOT SIMPOS's): 4096-byte pages; volume label page 1, free-extent page 2, VTOC pages 4-50 (26 entries a page, 78 words each: name 22, extension 5, owner 10, creation date and time, ten 3-word extents), file area from page 51; volume type 200; the I/O bus buffer at `16#40000`, size `16#10000` | HELD-SOURCE, kappa2 `kernel/flm/FLM.MAC` (macro_bank disk_layout, 1988) |
| A printed floppy example: `:create(#fdd_volume, Volume)`, `:retrieve(#directory, Device, ">device>fdd1")`, `:mount(Volume, Device, 0)`, `:link(Volume, ">FD1")`, `:make(#fdd_binary_file, File, "FD1>MYFILE", 20)`, `:close(File)` (the fourth argument of make/4 is not explained) | PRINTED, TM-388 (ESP Guide, 1987) PDF p21 (f9), Fig. 1-7 |
| "Device management controls input/output of disk, floppy disk drive, magnetic tape, printer and bitmap display"; the IPL "loads SIMPOS stored on the fixed disk" in user, developer or system mode; the file system "manages files and directories on secondary storage devices, such as fixed and flexible disks"; the magnetic tape system handles ANSI/JIS-labelled and unlabelled tape files and exchange with other models; "the user area is divided into a system area and directories, with a directory for each user" | PROSE, HELD manual `ifs/manuals/esp/ESPtex.tar.Z` `overview-e.tex:918-926, 1168-1180, 1255-1258, 1262-1268` |
| ⚠ TR-059's `:mount(Volume, Disk)` (1984) vs the held `fdd_volume` `:mount(V, DeviceDir, Unit)`: the stand-ins follow the held arity | — |

### 2.2 The on-disk layout (versions 4 and 5, 1990)

All from IPSJ 7G-2 (118591), Kato and Sato, Mitsubishi Electric Computer
Systems, 40th convention, PROSE TRANSLATION p1-2 and PRINTED Fig. 1-3.
This is the only held description of the late layout; the 1984 region and
page-table design (§2.1, TR-059 PDF p8-9) is ⚠ older.

- Initialising a volume makes a **system core** (システム核): the volume
  label, a minimal **file file**, a **free-block map file**, a **free
  file-file-record map file** and a minimal **root directory file**.
- The file file is a file of records. Creating any file allocates at least
  one record: its first half holds the file's attributes, its second half
  the block numbers the file owns; on overflow, `map_record`s are added in
  the file file. The file file's own blocks are scattered, but its map is
  fixed in the system core.
- A **directory** is a file of directory records (entry name and
  attributes), each pointing to a file-file record by record number
  (Fig. 1: `user`→256 in `>sys`, `me`→342, `file`→788).
- Opening `>sys>user>me>file` walks from the root: directory block,
  file-file record, repeated, then the data blocks.
- Freed blocks and freed file-file records go to the two bit-map files.
  From version 4, allocation searches first near blocks the file owns.
- **Volume compaction** (version 5, a function call): a "directory segment"
  (the directory's blocks, the file-file records they point to, the
  entries' data blocks) is moved into consecutive block numbers, with
  slack after each part; segments are laid out depth first (Fig. 3: system
  core, `>sys`, `>sys>user`, `>sys>user>me`, `>sys>user>me>you`,
  `>sys>library`). After compaction a new file's record and block are
  searched for from its parent directory.
- TR-524 compares the file identifier to a UNIX i-node number (PDF p9, f8,
  PROSE); 7G-2's file-file record number is that identifier (INFERENCE).

### 2.3 Files, records and access

| Fact | Grade, cite |
|---|---|
| 1984: three file types, **binary** (fixed-length 1- or 2-byte records), **table** (fixed-length records, size given at creation), **heap** (variable-length records with type and length fields); an **index file** is a table file with keys (hashed, duplicates allowed, no key order); general behaviour in class `as_file` | PROSE, TR-059 PDF p10-19 (f8-17); TR-055 PDF p16-17 |
| ⚠ 1989: "three types: binary files which are text files, table files (fixed-length records), permanent object files (frozen images of objects)"; no heap file | PROSE, TR-524 PDF p9 (f8) |
| Files are dynamically expandable; no allocation size at creation | PROSE, TR-524 PDF p9 (f8); TR-059 PDF p9 (f7) |
| 1984 protocol: `:open(#file, File, Name)`, `:create(#file, File, Name)`, `:close(File)`, `:remove(File)`; buffers `:record_data/2`, `:data_size/2`, `:set_data_size/2`; markers `:position/2`, `:set_position/2`, `:start_marker/2`, `:end_marker/2`; `:read(File, Buffer, Marker)`, `:write/3`, `:add(File, Buffer)`, `:delete/3`; taps `:tap(File, Tap)`, `:read(Tap, Buffer)`, `:write/2`, `:marker/2`, `:beginning/1`, `:end/1`, `:move/2`, `:move_to_beginning/1`, `:move_to_end/1` | PRINTED, TR-059 PDF p11-15 (f9-13) |
| TM-065 prints `class file` (nature `as_permanent_object`, `as_resource`, `with_lock`; class slot `pool_of_files`; instance slots `region`, `opened := no`, `disposed`, `io_status`; class `create/2`, `make/3`, `open/3`; instance `create_file/2`, `open/1`, `close/1`, `dispose/1`) and `class binary_file` (`read/3`, `write/3`, `tap/2` making a `#binary_file_tap`) | PRINTED, TM-065 PDF p12-14 (f10-12); TM-061 PDF p6-8 |
| ⚠ 1986-89 protocol: `:open(#binary_file, File, Path)` / `:make(...)` give a logical file; `:add_data/2`, `:put_data/2`, `:get_data/2`, `:read_next/1`, `:move(File, N)`, `:submit_add(File, ID)`, `:wait(File, ID)`, `:accessor(File, Acc)`; a logical file carries its own accessor (buffer and marker), so the user rarely handles them | PRINTED, TR-180 PDF p13 (f12) App. 2 (three programs); TR-524 PDF p12-13 (f11-12) |
| A remote read in 1991: `:open(#binary_file, File, Name), :size(File, Size), :new_buffer(File, Size/2, 16), :read(File), :get_data(File, String, _), :close(File)` | PRINTED, J. Inf. Proc. 14(1) p53 Fig. 9 (OCR) |
| Every I/O has a synchronous and an asynchronous form (`:add` / `:submit_add`); the synchronous one is submit then wait; `probe` tests for a reply; asynchronous double buffering gained about 20% (TR-524) or 20-30% (TR-180) | PROSE, TR-524 PDF p12 (f11); TR-180 PDF p6 (f5) |
| `read`/`write` are random access at a marker; `add` is sequential at a position the physical file keeps | PROSE, TR-524 PDF p12 (f11) |
| **Open modes** (four) and the physical file's state they are allowed from: `input` from closed or input; `shared` from closed, shared or output; `output` from closed or shared (and then suppresses the shared files' writes); `exclusive` only from closed. Input forbids writes | PRINTED, TR-180 PDF p7 (f6) Table 5.1; PROSE TR-524 PDF p14 (f13) |
| **Request modes**: `suppress` (wait until the suppression is released) and `immediate` (withdraw at once); given at open/make and on each request | PROSE, TR-524 PDF p14 (f13); TR-180 PDF p7 |
| A physical file queues suppressed requests in arrival order; a request that arrives while others wait is queued even if acceptable. Messages are `normal` or `express`; an aborted process's files send express abort messages that clear their requests and suppressions | PROSE, TR-524 PDF p15 (f14); TR-180 PDF p7-8 |
| Session semantics for input/output/exclusive; time-dependent for read/write in shared; UNIX semantics for add in shared | PROSE, TR-524 PDF p23 (f22) |

### 2.4 Names, versions, worlds

| Fact | Grade, cite |
|---|---|
| File name = identifier . extension . version (`humm.txt.3`); pathname `>sys>user>gee>humm.txt.3`, the first `>` the local root | PROSE, TR-524 PDF p9 (f8) |
| The version is assigned by the file system and incremented at each new creation; open without a version gets the latest; versions are mutable; **"Different versions are preserved until the user explicitly purge them"** | PROSE, TR-524 PDF p9 (f8) (the purge sentence is new: the OCR dropped it) |
| Writing to an existing pathname makes the next version | PROSE, TM-785 PDF p27 |
| A world is a set of aliases: alias `snoopy` for `>sys>user>gee` gives `snoopy:humm.txt`; aliases may name remote sites | PROSE, TR-524 PDF p9, p22 (f8, f21) |
| Global names are `Host::LocalName`; no remote mount and no global name service | PROSE, TR-524 PDF p10, p22 (f9, f21) |
| 1984: `"dir1>dir2>name"` from the process root, `">dir1>dir2>name"` from the system root; `:retrieve(#as_global_object, Object, Path)`, `:bind(Object, Path)` | PRINTED, TR-059 PDF p26 (f24) |
| The file manipulator lists a file with no type as `name..version` (`areas..1`, `timer..1`, beside `login.cmd.2`, `my_window.esp.5`) | SCREENSHOT, TM-181 PDF p4 |
| Example names written by applications: `>sys>simshow>Qbox`, `>sys>simshow>Abox`, reply `icpsi116-01-May-89-12-00-00.sim.1`; a wildcard delete `>...>*.*` | PROSE, TM-786 PDF p11-12 |

### 2.5 Directories

| Fact | Grade, cite |
|---|---|
| 1984 `directory_file` (an index file from names to record pointers): `:bind(DF, RecordPointer, Name)`, `:find/3`, `:replace/3`, `:rename(DF, Name, NewName)`; the same with pathnames; each volume has a root directory file | PRINTED, TR-059 PDF p23-25 (f21-23) |
| A **permanent directory** is the in-memory directory that fronts a directory file, so each stored object is restored once | PROSE, TR-059 PDF p27-28 (f25-26); TR-056 PDF p27-28 |
| Directory methods measured in 1987 (remote / local ms): `:make/c2` 1835/190, `:expunge/i0` 755/13, `:find/i2` 879/19, `:delete/i2` 934/20, `:undelete/i2` 930/20, `:add/i2` 1134/25 | PRINTED, TR-283 PDF p18 (f16) Table 3 (the arities are TR-283's) |
| 1989 local-call times (ms): directory `:retrieve/c` 69, `:make/c` 47, `:delete/i` 59, `:undelete/i` 58, `:find/i` 40, `:expunge/i` 24 (100 files); file `:make/c` 114, `:open/c` 76, `:open/i` 7, `:close/i` 9, `:read/i` 12 / 19 / 238 and `:write/i` 13 / 19 / 238 for 1K / 4K / 100K bytes | PRINTED, TR-524 PDF p36 (f35) Table 3 (rotated; read on the image) |
| Class `directory` inherits forty classes | PROSE, TR-524 PDF p8 (f7) |
| A file has a numerical identifier and may be linked under more than one name | PROSE, TR-524 PDF p9 (f8) |

### 2.6 Protection

| Fact | Grade, cite |
|---|---|
| ⚠ 1984 design: every global object (files included) has an owner and protection seals for owner, same group, public and super user, plus creation / modification / reference dates, a version and a lock (mixin `as_global_object`) | PROSE, TR-056 PDF p26 (f24) (OCR) |
| 1986+ (the built system): no user groups; a user holds up to ten passwords of at most 16 characters plus an implicit default password; a process gets a copy at its start | PROSE, TR-524 PDF p10, p16 (f9, f15) |
| Ranks: `super_U` (whole network), `super_A` (resident area), `super_N` (resident site), `general`; super users skip the access-list check, and are ranked down outside their region (the printed text says "super_N users" twice; the second is surely `super_A`) | PROSE, TR-524 PDF p16-17 (f15-16) |
| Each **directory entry** (not each file) has a network publicity `g` / `l` and an access list of up to five `<Password, ControlRight, AccessRight>`: the meta password `$owner`, up to three user passwords, one default. Control right `f` find, `d` delete and rename, `m` modify the rights, `a` add passwords (read on the image; the OCR's `n` is wrong). Access right `r` read / look up, `w` overwrite / delete entries, `a` append / register entries | PROSE, TR-524 PDF p17 (f16) |
| Granting: at each entry on the path, publicity check, rank check, access-list check; the logical object gets the union of the granted rights (original capability), cut by the open mode (current capability, e.g. input drops `w`, `a`) | PROSE, TR-524 PDF p17-18 (f16-17) |
| Fig. 3: process P4's password list `$owner`, `olive`, `brute`; the directory entry of `humm.txt` in `>sys>user>gee` has password / control / access rows `$owner` fdma rwa, `olive` f rwa, `popeye` f r, *default* none none; P4's logical file gets rwa / rwa (original / current), open mode shared | PRINTED, TR-524 PDF p13 (f12) |
| The 1987 manipulator: files and directories protected by passwords; the password used at login sets the rights (update, delete, read); a user's network reach is one PSI, the composite network, or the whole network | PROSE TRANSLATION, TM-401 PDF p11 (f10) |

### 2.7 Implementation

| Fact | Grade, cite |
|---|---|
| A **file manager** process dispatches requests from customers (files are `io_port`s on its manager channel) to device handlers (interrupt processes, each with a handler channel; a volume is the device port); created at boot | PRINTED Fig. 5.1-5.3 + PROSE, TR-059 PDF p28-32 (f26-30) |
| 1986: logical files (owned by user processes) and physical files (all under the one file manager process, its single channel shared): the PSI-I limit of 63 processes forced it | PROSE TRANSLATION, TR-180 PDF p5 (f4); TR-524 PDF p11 (f10) |
| Class diagrams of the 1986 system (App. 1): `logical_file` ← `as_agent_of_physical_file`, `logical_object`, `with_external_port`, `with_disk_file_utility`, `file_accessor`; `logical_object` ← `as_agent_of_physical_object`, `with_protection`, `as_resource`, `with_lock`; `binary_file` ← `logical_file`, `binary_file_accessor`; `table_file` ← `binary_file`, `table_file_accessor`; `directory_file` ← `table_file`; `instance_table_file` ← `table_file`, `as_instance_file`; `file_file` ← `instance_table_file`; `physical_file` ← `as_permanent_object`, `as_physical_file_interface` (refers to `record_pointer`, `disk_page_map`, `volume`); `physical_directory_file`, `physical_instance_table_file` ← `physical_file`; `physical_file_file` ← `physical_instance_table_file`; `string_buffer`, `vector_buffer` ← `buffer`; `table_file_marker` ← `binary_file_marker` ← `file_marker`; `table_file_tap` ← `binary_file_tap` ← `file_tap`; `access_status` ← `primary_access_status`, `with_error_status`, `with_io_status`, `with_disk_io_status`; `standard_input_file` ← `as_standard_input`, `as_resource`; `standard_output_file` ← `as_resource`, `as_standard_output`; `file_message` ← `as_recyclic_object` (← `with_generation_id`), `keyed_message` (← `message`); `file_manager` ← `as_program` | PRINTED, TR-180 PDF p12 (f11) (read on the image) |
| Size: 1984 estimate 3K lines of ESP; 1986: 65 classes / 1,142 methods in the control part, 74 / 1,428 in all, about 10K / 15K lines; design one month, implementation three, about ten person-months; 1987-91: the local file system 25.5K lines, ROAM added 2.7K (about 10%) | PROSE, TR-059 PDF p32 (f30); PRINTED TR-180 PDF p9 (f8) Table 8-1; PROSE TR-283 PDF p10, J. Inf. Proc. 14(1) p53 |
| 1986 timing of a one-page I/O: 15 ms inside the file system (1.5 logical file, 9 process switch and locking, 3 physical file) | PRINTED, TR-180 PDF p9 (f8) Table 8-2 |
| Class redefinition of a stored file's class is restricted (the system cannot re-check the disk) | PROSE TRANSLATION, TR-180 PDF p10 (f9) |

### 2.8 The network file system

| Fact | Grade, cite |
|---|---|
| 1986: a file server process on each PSI takes other PSIs' requests and issues them like a local user process | PROSE TRANSLATION, TR-180 PDF p2 (f1) |
| 4D-11 (1986): one request command per file-object method; `open` returns the file's management information; every manipulator command works on another PSI as locally; NETCP to a VAX needs a program on the VAX; 100 KB in 13-52 s (RS-232C about 480 s) | PROSE + PRINTED, IPSJ 114016 p1-2 |
| Remote file functions: create/delete, open/close, read/write, status inquiry, transfer both ways; a PSI with a large disk can serve files | PROSE TRANSLATION, IPSJ 36239 p8 |
| 1987+: ROAM gives proxy objects; files and directories are complete global objects (inherit `remote_object`), buffers and markers incomplete ones (`as_remote_object`) carried as extra information; method stubs `:g_call`, `:r_call`, `:l_call`, `:x_call`; PSI-NET preferred over TCP/IP; 4200-byte packets | PROSE, TR-524 PDF p18-21 (f17-20), p24 (f23), p28 (f27) |
| Costs: open and close 16 ms local, 922 ms remote; read 420 bytes/s local, 14 remote (as printed; surely kbytes/s) | PROSE, TR-524 PDF p28 (f27) (OCR) |
| FTP (1988): image and ASCII modes (ASCII ↔ JIS 16-bit), remote delete and rename, change and list directories both sides; wildcard transfers from the directory window | PROSE TRANSLATION, IPSJ 115248 p1-2 |

### 2.9 Utilities

| Fact | Grade, cite |
|---|---|
| The file manipulator was "work remaining" in 1984: "an integrated utility to manipulate files using a window" | PROSE, TR-059 PDF p33 (f31) |
| 1987 file manipulator: works on files, directories and volumes; directory menu; copy and append local↔remote and remote→remote; delete (recoverable until expunge); expunge all deleted files in the current directory; undelete; **purge** (expunge all same-name files but the latest version); attribute display; character display; hex dump; rename; make a child directory; erase a directory | PROSE TRANSLATION, TM-401 PDF p8, p10-11 |
| The drawing tool saves only to the fixed disk; floppy copies go through the manipulator (`copy`, and a `copy_te?t` item for drawings, partly legible) | PROSE, TM-785 PDF p21-23 |
| `file_backup` (`superuser##file_backup`): `:create/2`, `:set_input/2`, `:set_output/2`, `:restore(B, 0, ">sys>user>cgs")` ("load from drive 0"); the shell command `far` runs it | HELD-SOURCE, gog-esp `CGS_INSTALLER.esp:97-105`; kappa2 `login.com:89` `{far,'superuser##file_backup'}` |
| The MT manipulator: "initializes magnetic tape, saves disk files on magnetic tape, and restores it; provides the I/O function for cartridge magnetic tape (CMT)"; the file manipulator "displays files and directories, copies, deletes and lists the contents" | PROSE, ESPtex `overview-e.tex:1418-1422, 1437-1440` (ifs/manuals/esp) |
| **Fileman** (田中裕一, ICOT 6th lab, manual 1st ed. 1989-12-01): a keyboard-driven file shell on the PSI combining "SIMPOS's pmacs, file manipulator, Librarian (part), ftp, code conversion"; no PSI-net functions, no floppy; chapters: start, pmacs, shell, file, ftp, code-conversion commands | PROSE TRANSLATION, TM-985 PDF p2-3. NOT HELD (the archives' only `fileman` is GNU readline's example) |

## 3. Selectors: held code against our stand-ins

**Method** (OURS, `docs/simpos/subsystems/tools/fs_selectors/run.sh`, about
two minutes; reads the held archives in memory, writes nothing to the
repo): ESP by content (3,018 members, 52 archives, 108,451 sends, typed by
`asm/simpos_census/espscan.py`); compiled cells by `psi/fepread/ptfread.py`
for the five packages with no held source (pimfep, pimscsi, pimmcsp,
pimmutil, mpsicspR). A class send `:m(#C, ...)` is typed; an instance send
is typed only when its receiver was bound in the same clause by a
constructor-like class send to a file class (INFERENCE), and a
`directory retrieve*` result is typed `retrieved(directory)` (any file
class). Everything else with a file-like receiver name is "untyped".
"Implemented" means a stand-in method (`psi/standin/*.esp`, inherited
natures included, via `esp_census.Provided`), a kl0 or `simpos_files`
model, or kl0's generic class protocol.

**The tables:** `notes/file_system_selectors.tsv` (352 rows: class, kind,
selector/arity, call sites, archives, an example site, the call's shape,
implemented_by) and `notes/file_system_selectors_cesp.tsv` (81 rows, the
CESP ports' own library, kept apart).

| | rows | call sites | MISSING rows | MISSING sites |
|---|---|---|---|---|
| typed | 180 | 2,948 | 103 (+1 ambiguous) | 322 |
| untyped (noisy) | 172 | 1,695 | 113 | 456 |
| CESP typed | 24 | 88 | 11 | 21 |

**Typed MISSING, by class** (`c:` a class method; sites in brackets):

| Class | MISSING sites | Selectors |
|---|---|---|
| `directory` | 79 | c:make/4 (30), c:retrieve_with_wildcard/3 (13), c:remove/4 (11), c:directory/6 (9), c:make/3 (4), c:remove_with_wildcard/4 (4), c:directory/5 (3), c:kill/3 (2), c:current_directory/2 (1), c:rename_with_wildcard/6 (1), find/3 (1) |
| `binary_file` | 48 | c:open/3 (10), close/2 (6), new_buffer/3 (6), c:open/4 (4), get_data/2 (4), read/1 (4), move/2 (3), read/3 (3), put_data/2 (2), write/3 (2), c:open_/3 (1), set_size/2 (1), tap/2 (1), volume/2 (1) |
| `fdd_volume` (no class) | 42 | dismount/1 (16), mount/3 (7), get_sub_info/2 (6), c:create/2 (4), c:get_physical_units/2 (3), file_names/2 (3), link/2 (3) |
| `fdd_binary_file` (no class) | 32 | close/2 (4), size/2 (4), c:make/3 (3), c:open/3 (3), close/1 (3), c:make_only/3 (2), c:open/5 (2), file_name/2 (2), open/3 (2), c:make/4, c:make_only/4, get_data/2, new_buffer/3, read/1, read/3, write_data/2 (1 each) |
| `file_utility` | 21 | c:delete/3 (12), c:compress/4 (2), c:decompress/4 (2), c:delete_file/3 (2), c:append/3, c:kill/2, c:rename/4 (1 each) |
| `retrieved(directory)` | 20 | find/3 (6), delete/3 (3), purge/1 (3), change_creation_date/2 (2), purge/2 (2), directory/5, dismount/1, new_buffer/3, read/1 (1 each) |
| `fdd_binary_file_tap` (no class) | 19 | c:create/3 (6), write/2 (6), read/2 (5), at_end/1 (2) |
| `binary_file_tap` (no class) | 12 | c:create/3 (6), at_end/1 (2), read/2 (2), write/2 (2) |
| `standard_output_file` | 7 | set_unparsing_operator/2 (3), putt/3 (2), quote_atom/1 (2) |
| `disk_unit` (no class) | 6 | c:get/3 (3), c:get_free_map_with_unit/2 (2), c:create/5 (1) |
| `disk_io_message`, `disk_io_request` (no class) | 5 | c:take/2 (2), c:create/2, c:take/3, c:take/7 (1 each) |
| `fdd_volume_utility` (no class) | 4 | c:initialize/3 (4) |
| `file_backup` (no class) | 4 | c:create/2, restore/3, set_input/2, set_output/2 |
| `image_file` (no class) | 4 | c:load/5 (3), c:get_attribute/8 (1) |
| `pathname` | 3 | c:last/4 (2), c:straighten_up/5 (1) |
| `table_file` (no class) | 3 | c:make_only/4, get_data/2, read/1 |
| `permanent_directory` (no class) | 2 | c:make/3 (2) |
| `world` | 2 | c:world/2 (2) |
| `standard_input_file` | 1 | get_unparsing_operator/2 |
| `as_pimos_string_io_device` (PIMOS's, pimfep) | 5 | c:class_object/2 (3), create_menu/1 (1), get_distribute_info/3 (1); and slot/2 (2 sites), the one AMBIGUOUS row |
| `cmt_device`, `fdd_multi_volume`, `vax_file_transfer` (no class) | 3 | c:release/1, c:remove_at/3, c:create/2 |

"MISSING" means no registered stand-in, model or held class answers the
selector; it is not a run failure observed. The sums of this table are the
103 MISSING rows / 322 sites plus the one ambiguous row.
Untyped MISSING rows are dominated by non-file receivers (`class_object/2`,
window `set_position/3`, `kill/1`); the file ones among them are kappa2's
backup (`write/3`, `open/2`, `define/2` on a volume, `file_name/2`), cil's
`dispose/1` and examds' `at_end/1`. Positive control: the selectors the
docstrings name as stood in (`directory` class `delete/3,4`, `rename/5`,
`parent_directory/5`; `file_utility` `copy/3`) all show as
implemented; `binary_file` class `open/3` is
genuinely absent (`psi/standin/binary_file.esp:43-46` says so).

Where the census's callers are: the directory and `file_utility` rows are
spread over most applications (MENDELS, GOG, Metis, KWIC, Voronoi, helic2);
every `fdd_*`, tap, `disk_*`, `cmt_device` row is Kappa-II's backup and
volume utilities (`kappa2/utility/bck`, `lvm`, `kernel/flm`) or cil's
installer.

## 4. Gaps, and a proposal to fill them

### 4.1 What no held source gives

- the SIMPOS 「入出力編」 manual's method reference (the argument meaning of
  `directory make/4`, `directory/5,6`, `remove/4`, `file_utility delete/3`);
- the byte layout of the system core, file-file record and directory
  record (7G-2 gives the structure, not offsets);
- the floppy format (beyond 256-byte sectors and cil's 70-file limit);
- the MT format, `file_backup`'s save format (2026-12-27: the tape classes'
  names and selectors are HELD as usage in Kappa-II, `TGTSMT.ESP` and
  `BCKFIF.ESP`: `tape_device`, `labeled_volume`, `fixed_length_tape_file`, ...;
  `psi/readme/magnetic_tape.md`);
- the file manipulator's screens after 1986, and its volume functions.

### 4.2 Interpolation, ranked by what held programs need

1. **The directory and `file_utility` class methods** (120 sites across
   most applications). Bodies over the existing tree (`psi/simpos_fs.py`):
   `make/3,4` as Table 3's `:make/c` (create a directory; the fourth
   argument by the callers' use); `remove/4` and `*_with_wildcard` as
   delete over a pattern with `*`; `purge/1,2` as TM-401's purge (expunge
   every version but the latest) with TR-524's "versions are preserved
   until purged"; `file_utility delete/3`, `rename/4`, `append/3` as the
   manipulator's commands (TM-401, 4D-11). Label INTERPOLATED (selector
   HELD, body INFERENCE).
2. **`binary_file` class `open/3,4`, the instance data methods, taps and
   `table_file`** (63 sites): `open/3` = TR-524's `open/5` with the
   defaults the CESP port uses; open and request modes enforced per TR-180
   Table 5.1 (one process today, so mostly unobservable, but cheap); taps
   by TR-059's tap protocol (`read/2`, `write/2`, `at_end/1`, advance by
   records read); `table_file make_only/4` with the record size in the
   file. Label INTERPOLATED.
3. **The floppy as a small volume** (97 sites, Kappa-II backup and cil
   install only): `fdd_volume` mount/link/dismount as TR-059's
   mount/link, backed by a host directory per unit; `get_sub_info/2`
   reporting 256-byte sectors and a 70-file limit; `fdd_binary_file` as
   `binary_file` over that volume; `fdd_volume_utility initialize/3`
   empties it. INFERENCE; the held arities rule.
4. **`file_backup` and the MT** (5 sites): GOG's installer `restore`s
   from drive 0 into `>sys>user>cgs`; stand in as a copy from a host
   directory holding the archive's files. OURS.
5. **`disk_unit` / `disk_io_*`** (11 sites, Kappa-II's own file manager
   only): a raw page device of 4 KB pages over a host file, so Kappa's
   held FLM lays its own held format (FLM.MAC) on it. INFERENCE.
6. **Protection**: no held program sends a password or rights selector
   (none appears in §3), so grant everything and keep `owner_name/2` as
   now; document the TR-524 model in the stand-in header. INFERENCE.
7. **Network**: `remote_or_local/6` and `Host::` names already resolve a
   local node; a remote node refuses (only multi-PSI needs more).
8. **On-disk layout**: last. No held program reads SIMPOS's own disk
   format; if a disk image is ever written (for PSI/UX fidelity), follow
   7G-2's system core with 1 KB pages and 4-page blocks; offsets OURS.
   Since 2026-12-14 the live tree persists on a HOST directory instead
   (`psi/simpos_disk.py`, OURS: one host file per `PATH.VERSION`, 16-bit
   text words; `psi/readme/simpos_disk.md`). It needed none of the
   MISSING selectors above: the edit-recompile loop runs on Pmacs's save
   (kl0 `file_new_version`) and the held catalogue's reads. Since
   2026-12-15 `directory` instance `purge/1` is stood in (TM-401's purge,
   `psi/simpos_files.py`, RECONSTRUCTED-FROM-MANUAL) and the file
   manipulator offers it as `purge`; `purge/2` is still MISSING.
   Since 2026-12-27 there is also a volume image with 7G-2's system core
   (`psi/simpos_volume.py`, optional, offsets OURS), and the `fdd_*`
   classes run cil's installer and Kappa-II's backup clauses on floppy
   images (`psi/floppy.py`); `psi/readme/disk_volume.md`.

The rows go to the stand-in work as one RECONSTRUCT item per class; the
register (`docs/gaps.md`) already counts these classes through the census
rows (`CLS-binary_file_tap`, `CLS-permanent_directory`, `CLS-table_file`)
and the stand-in audit, so no hand-kept row is added here.

## 5. Leads: held and not held

| Lead | Status |
|---|---|
| TR-059, TR-055/056/057, TM-065/061, TR-283, TR-524, TM-401, TM-146, TM-181, TM-785/786, IPSJ 118591 (7G-2), 114016 (4D-11), 36239, 115248, Giho 9106 | HELD (read, §1) |
| TR-180 (the 1986 shared file system; TR-524 ref. [46] misprints it "TR-108", checked on TR-524 PDF p33) | NEW, HELD: fetched 2026-12-14, `lit/trtm/tr0180.pdf` (`LIT_MANIFEST.md` addendum 2026-12-14) |
| TM-985 (Fileman) | NEW, HELD: fetched 2026-12-14, `lit/trtm/tm0985.pdf` |
| Yoshida, "Remote Object Access Mechanism", J. Inf. Proc. 14(1), 1991 (TR-524 ref. [47]) | NEW, HELD disk-only: `lit/ipsj/59715_IPSJ-JIP1401006.pdf` |
| Komatsu, Mano, Konagaya, Hattori, 「SIMPOSのファイル・サブシステム」, IPSJ 29th convention (1984) 4E-8 | HELD since 2026-12-28: TM-078 PDF p42-43. Read: binary, heap (variable-length), table (fixed) and index files; the "file file" is the VTOC, one a mounted volume; a directory is a file from names to record pointers. It adds nothing to §1 that a later source does not have |
| Kawakami, Ueda, Horie, Hattori, 「SIMPOSの資源管理」, IPSJ 29th (1984) 4E-2; Takayama, Hattori, 「SIMPOSのネットワーク・サブシステム」, 29th (1984) 4E-7 | HELD since 2026-12-28: TM-078 PDF p30-31, p40-41 |
| Hattori, Yokoi, "Concepts and Facilities of SIMPOS Network System", ICOT TR "to appear" | NOT HELD; no such title in the TR list (TM-061 ref. [8]) |
| 「SIMPOSプログラミング説明書(II) 入出力編」 (1987), MELCOM PSI manuals MP3002-* | NOT HELD; no new catalogue hit 2026-12-14 (NDL Search, CiNii Research) |
| SIMPOS使用説明書 / 操作説明書 / (1.5版)変更点 (1985) | RECORD-ONLY (JAIST library catalogue, `LIT_MANIFEST.md`) |
| Fileman (Tanaka, ICOT, 1989) and its manual | NOT HELD (archive members searched by content) |
| Any SIMPOS or PSI/UX disk, floppy or MT image | NOT HELD (`environment_audit.md`; `icot_software_survey.md` §5.2) |

The not-held documents are also listed in `docs/named_not_held.md` §5.
