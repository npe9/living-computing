# A disk and a tape through PIMOS's `scsi_request` (2026-12-27)

`scsi.kl1` (OURS) asks PIMOS for its SCSI request server and reads and
writes blocks on a disk and records on a tape. Run it with

    python3 ref/native/shell_check.py --n 4 --case scsi --case scsiuser

or by hand, `demo.py none --shell --user super_pimos --file scsi.kl1
--disk d.img --tape t.tap`. `out_scsi.txt` is one such session,
`script_scsi.txt` what was typed.

| Part | Status |
|---|---|
| `scsi_request` server, its filter, DAM and SAM drivers, bus scan | HELD, run as ICOT compiled them (`pimosobj.tar.Z`) |
| the command blocks and the form of every answer | HELD (`bios/scsi/DAM.kl1`, `SAM.kl1`, `scsi_common.kl1`) |
| 512-byte blocks, last block 1,312,343, disk at unit 2 | HELD (a comment in Kappa-P's `io_scsi.kl1`); that the number is the last block, not the count: INFERENCE |
| the disk and tape themselves, `ref/pimm/scsi_targets.py` | OURS: no image or drive firmware is held |
| image formats: raw blocks; SIMH `.tap` | OURS |

What the session showed about the held code:

- **Only `super_pimos` may use the server.** It registers with
  protection `{0,0,2#"110"}` (`scsiRserver.kl1` `go/3`), so uid 0 and
  group 0 alone pass. For user `pimos` the request answers `abnormal`
  (case `scsiuser`). It stays so (owner, 2026-12-27): use
  `--user super_pimos`.
- **The tape's `mode_select` sends no parameters.** `SAM.kl1` gives the
  built-in a length of 0 where `DAM.kl1` gives the list's length. The
  target answers ILLEGAL REQUEST; the block length is set with
  `--tape IMG,block=N` instead.
- **`DAM.kl1` reads with 28h and writes with 2Ah**, not READ(6) and
  WRITE(6).
