# recon: lost ICOT programs, reconstructed from held documents

Every program here is OURS, written from the reports named in its page
(owner, 2026-12-26: reconstructing lost ICOT programs from held documents
is allowed, labelled). None is an original. Labels, in each page and
source: RECONSTRUCTED-FROM-MANUAL (the behaviour a report prints),
INFERENCE (a reading of it), OURS (what no report says), HELD-SOURCE
(ICOT's own code, called unchanged).

| Program | Page | Runs on | Test |
|---|---|---|---|
| Time Warp router (RCN-timewarp_router) | [timewarp_router/README.md](timewarp_router/README.md) | PIMOS, 1-4 PEs | `timewarp_router/test_twr.py` |
| MASCOT, multiple alignment (RCN-mascot) | [mascot/README.md](mascot/README.md) | PIMOS, 1-4 PEs, with IFS 55, 56, 76 | `mascot/test_mascot.py` |
| PHI, deductive database (RCN-phi) | [phi/README.md](phi/README.md) | PIMOS, 1-4 PEs | `phi/test_phi.py` |

They run on the held PIMOS 3.6 on `ref/native` (`MULTICORE.md`).
Shared: `pimos_run.py` types a session at the shell and reads back the
files the program wrote (`held` takes KL1 sources out of an IFS archive); `out.kl1` opens such a file.

    python3 recon/pimos_run.py --n 4 FILE.kl1 ... 'GOAL.' ...
