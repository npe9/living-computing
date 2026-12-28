# `psi/`: SMS, the Strategy Management Shell (IFS No.8), on 64 PEs and SIMPOS (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). SMS runs a job
several times at once, each with another way of spreading its goals over the
processors, and leads the next time with the fastest. The jobs run on a
virtual machine of 8 x 7 processors, a FGHC interpreter on each of 56 PEs.
Archive `docs/nonlocal/ifs/symbolic-proc/pimos/strtgysh.tar.Z`. The run:
`../strtgysh.py` on `../app_link.py` and `../many_pim.py`; the tape
`../app_tapes/strtgysh.json`; the test `../test_strtgysh.py`.

**State: done, RUNS-MATCHES.** The oracle is the best of this set: the manual
(`doc/usage.tex`) prints six screens of the PSI, taken on 6 April 1992, and
the archive holds them dot for dot (1280 x 1024).

| `usage.tex` | the Virtual Machine Map here |
|---|---|
| 1 the start (shot0) | empty, as printed |
| 2 the queens' automatic run: a main task and two experiments (shot2) | **the same 512 x 448 dots** |
| 3 one task ended (shot3) | one task's 12 processors gone; there another of the same three |
| 4 all ended (shot4) | **the same dots** |
| 5 queens and primes, six tasks (shot10) | **the same dots** |
| 6 one of the six ended (shot11) | one task's 12 processors gone; there another |

Which task ends first is timing. It decides the leading strategy after the
first run too (printed: `[q,qfilter]`; here `[q]`); the first, `7,
[queen,q,qfilter]`, is as printed.

The screen as a whole is not the PSI's: its window labels are white on black
and 24 dots high, and its font_13 is not held (test_11 stands in). So the map
lies 2 dots left of and 15 above the printed place. The printed panel also
shows an older `prime(100,x)`; the release's own ESP says `prime(10,x)`.

## What it needed

- **64 PEs with a front end**: `../many_pim.py`, PIMOS on N PEs of
  `ref/native`, one thread a PE, linked to the PSI while goals run (the
  automatic mode is never idle). It boots from the LINK checkpoint in about
  a minute, 4 GB at the peak. In `ref/native`: a System's PEs no longer
  write the 600 MB of empty cells each held (64 did not fit in 15 GB); and
  two switches, off by default.
  - `PIMNATIVE_VECTOR_MRB_OFF`: a vector just made is singly referenced.
    The emulators mark it multiply referenced (a declared simplification),
    so the interpreter's memory of 100,000 cells was copied for every
    variable bound. On PIM/m it was updated in place.
  - `PIMNATIVE_HEAP_INSURANCE`: how early a collection is asked for.
- **The Prolog step**: INSTALL wants "a conventional PROLOG system";
  SWI-Prolog's traditional mode runs `gcompile.pl` as shipped.
- **Two faults of the release**, mended in memory (labelled in
  `../strtgysh.py`): a package name, and `vtrans.kl1`, whose table suspends
  on the unbound arity its caller gives it, so that no task with a strategy
  ever ended.
- **Stand-ins**: `as_choice` (its body is lost; the items' look measured on
  the 1992 screens), the outline of `draw_filled_rectangle/8`, the create
  option `margin(Left, Right, Top, Bottom)` (class switch `keep_margins`).
