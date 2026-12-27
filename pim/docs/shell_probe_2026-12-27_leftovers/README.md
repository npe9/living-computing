# The leftover PIM-side pieces (2026-12-27)

KL1 programs that use, through PIMOS's own code, pieces that were
documented but missing. `ref/native/shell_check.py` drives each.

| File | Case | What it uses |
|---|---|---|
| `mfep.kl1` | `mfep` | two FEPs on the SCSI and one over the network (`ref/pimm/fep_multi.py`) |

    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/shell_check.py --n 4 --case mfep
