# The leftover PIM-side pieces (2026-12-27)

KL1 programs that use, through PIMOS's own code, pieces that were
documented but missing. `ref/native/shell_check.py` drives each.

| File | Case | What it uses |
|---|---|---|
| `mfep.kl1` | `mfep` | two FEPs on the SCSI and one over the network (`ref/pimm/fep_multi.py`) |
| `../../ref/pimosfs/*.kl1` | `pfs`, `pfs2`, `pfskappa` | a PIMOS file system on a SCSI disk |
| `gcx.kl1` | `gc_crosscheck.py` | goals and mergers lost at a collection |

    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/shell_check.py --n 4 --case mfep

`gc_crosscheck.py N OUTDIR` runs `gcx.kl1` on `ref/pimm` and on
`ref/native` and compares every trace line. What is lost at a collection
is reported on both; the Bluespec core has the collector
(`bsv/PimmGcBox.bsv`) but no deadlock detection at all, so nothing was
added there. No model reuses single cells (`collect_*`, the MRB): memory
comes back only at a collection.
