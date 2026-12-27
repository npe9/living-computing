# ref/rcn: lost KL1 programs rebuilt from their reports

The reconstruction track (`docs/reconstruction_survey.md` §4) for programs
whose host is KL1. No source of theirs is held. Each has its own directory,
runner, test and page.

| Program | Page | Test |
|---|---|---|
| the parallel SUP-INF solver (`RCN-supinf`, TM-882) | [readme/supinf.md](readme/supinf.md) | `test_supinf.py` |
| POOL, a parallel object-oriented language, and ESCOPS (`RCN-pool`, TM-803) | [readme/pool.md](readme/pool.md) | `test_pool.py` |

`kl1host.py` runs a program on either host: PDSS (`ref/pdss`; needs no
checkpoint, what the tests use) or PIMOS on the native emulator
(`ref/native`, from a snapshot of `PROMPT.pkl`):

    pypy3 -I ref/native/export_image.py ~/pim-checkpoints/PROMPT.pkl SNAP   # once, ~1 min, 650 MB
    python3 ref/rcn/supinf.py 21                 # PDSS
    python3 ref/rcn/supinf.py --pimos SNAP 21    # PIMOS

What a PIMOS run gave is pinned in `pins/`, with the digest of the sources
it was made from, so the tests notice a stale pin without the checkpoint.
