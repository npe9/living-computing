# The FGCS'92 PIM/m benchmark programs, rebuilt (REC-A6)

Written 2026-12-27. The PIM/m paper of FGCS'92 (Nakashima et al.,
`docs/nonlocal/lit/fgcs/1992/FGCS92en-proc1/92ePIM-2.pdf`, printed pp.
432-433; the same text as TR-742) measures four programs: append,
best-path (90,000 nodes), pentomino (8 x 5 box; also 10 x 6) and the
15-puzzle. This page is about pentomino and best-path.

**Neither program is held.** The held archives were searched by member
name again on 2026-12-27 (`docs/nonlocal/ifs`, `docs/nonlocal/icot-other`):
no pentomino; of best-path only ICOT's driver, `pdss.tar.Z` member
`sample/bestpath.kl1`, which calls a module `bp` that is nowhere. So both
are **OURS, RECONSTRUCTED from their printed descriptions**. They are not
ICOT's text, and a time or a reduction count of theirs is not ICOT's.

## The sources

| What | Where |
|---|---|
| what pentomino does, its search, the two-level load balancing | TR-531 3.2.1, printed p. 12 (`docs/nonlocal/lit/trtm/tr0531.pdf`, page image) |
| what best-path does, its grid, its mapping, packets as goals with priorities | TR-531 3.2.1, printed pp. 12-13 and note 3 |
| the problem sizes | the FGCS'92 paper, Table 1 and Figure 10 |
| best-path's call, its arguments, the numbering of the vertices | the held driver |
| the reports that describe the two algorithms in full | TR-526 (load balancing), TR-587 (best-path's mapping), named by the paper's references and the TR list: **not held**; the ICOT museum's host was not reachable from the session that wrote this |

## The programs (`ref/native/fgcs92/`)

- `pentomino.kl1`: `pentomino:go(Box, PerGroup, Depth1, Depth2, Count)`.
  An exhaustive OR-tree search; the master expands the tree to a fixed
  depth, processor groups ask it for super-subtasks, each group's PEs ask
  the group for subtasks, a PE asking when it has nothing better to do.
- `bp.kl1`: `bp:bp/8`, the module the driver calls. Every vertex is a
  process; a cost packet is a goal on the neighbour's PE whose priority
  falls with its cost; the end is found by a short circuit.
- `fgcs92.kl1`: a goal that prints what best-path found.
- `fgcs92_oracle.py`: the same answers by other programs (below).

INFERENCE, each said in the files' headers:

- TR-531's puzzle is "ten various shaped pieces, each made up of four unit
  squares" on 5 x 8: read as two of each of the five four-square shapes,
  the two of a pair not told apart. The 10 x 6 box takes the twelve
  five-square pieces. The FGCS'92 paper gives no pieces, only the boxes.
- The driver's `RParam = {13,13,13,99,99,100}` makes the random edge costs.
  Only the use of 100 as their bound and of the three 13s as seeds is
  taken up, by a generator of ours: the costs are not ICOT's, so neither
  are the least costs.
- `bp/8`'s last two arguments are a difference list of the results.

## What they give, on 4 PEs under PIMOS 3.6

The rows are in [`ifs_uncovered.md`](ifs_uncovered.md) (`pentomino_*`,
`bestpath_*`, `pdss_bestpath`), run by `ref/native/ifs_uncovered.py`. The
reports print no answer, so no row is RUNS-MATCHES. What was checked is
our program against another program of ours:

| Problem | Answer on PIMOS | `fgcs92_oracle.py` |
|---|---|---|
| 8 x 5 box | 3,106 packings | the same, a bit-mask search |
| 10 x 6 box | 9,356 packings (1,394 M reductions) | the same, a bit-mask search (4 x 2,339) |
| 6 x 6 grid | 36 reached, sum 4,827, greatest 293 | the same, Dijkstra |
| 160 x 160 grid (TR-531's) | 25,600 reached, sum 98,776,845, greatest 6,997 | the same, Dijkstra |
| 300 x 300 grid (the paper's 90,000 nodes) | 90,000 reached, sum 795,015,713, greatest 16,849 | the same, Dijkstra |

Beside the printed reduction counts (TR-531 Table 2, 4 PEs): ICOT's
pentomino 8,317 K on 5 x 8, ours 5,765 K; ICOT's best-path 988 K for the
search alone on 160 x 160, ours 2,245 K for the grid and the search
together. The same order; no more is claimed.

**Not done:** the speed-up curves of Figure 10. They need up to 128 PEs
and a timing model; `ref/native` is not cycle-accurate, and the container
these runs were made in has 4 cores.
