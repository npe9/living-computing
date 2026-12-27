# The Time Warp router (RCN-timewarp_router)

**What it was.** A parallel gridless LSI router by Y. Matsumoto and
K. Taki (ICOT), KL1 on the Multi-PSI and the PIM/m. Nets are routed at
the same time; the Time Warp mechanism (Jefferson) undoes what was done
out of order, so the result is that of routing them one by one. The
program is not held. `twr.kl1` is a reconstruction (OURS code).

**Sources, all in git, read on the page:** TR-805 (`lit/trtm/tr0805.pdf`,
9 pp.), TR-830 (`tr0830.pdf`, 11 pp.), "Applications of the Time Warp
Mechanism to LSI-CAD" (`lit/fgcs/1994/FGCS94jp-work6/94jLOGS1.pdf`, pp.
6-8). TM-1250 is in git too but was not used. Held code looked at for the
idiom: IFS 59 `logisim/engine.kl1`, `tw_ctrl.kl1`. IFS 58 is a different
router (line processes, no rollback) and gave nothing. Page numbers below
are PDF pages.

## What is rebuilt, and from where

| Part | Source | Label |
|---|---|---|
| two layers, tiles from slicing at the obstacles' vertices | TR-805 2.1 Fig. 1, TR-830 2 | RECONSTRUCTED-FROM-MANUAL |
| A* over tiles, f = g + h, h = Manhattan + least bends, nearest square | TR-830 2.1, Fig. 4 | RECONSTRUCTED-FROM-MANUAL |
| objects: a tile (its state several sub-rectangles), a start, a target | TR-830 3.2 Fig. 7; 94jLOGS1 5.3 | RECONSTRUCTED-FROM-MANUAL |
| messages search, terminate, traceback, and antimessages | TR-830 3.2-3.4 | RECONSTRUCTED-FROM-MANUAL |
| timestamp (net, f) | TR-830 3.3 | RECONSTRUCTED-FROM-MANUAL |
| rollback only if the same sub-rectangle is touched | TR-830 4.3 Fig. 10 | RECONSTRUCTED-FROM-MANUAL |
| a scheduler a node, smallest timestamp first | TR-830 4.2 | RECONSTRUCTED-FROM-MANUAL |
| objects dealt round-robin | TR-830 4.4 | RECONSTRUCTED-FROM-MANUAL |
| a limit on each net's path length | 94jLOGS1 5.5 | RECONSTRUCTED-FROM-MANUAL |
| experiments (a) all nets at once `tw`, (b) one by one `seq` | TR-830 5 | (a) as printed; (b) INFERENCE: one net's search is Time Warp here too, not a separate parallel A* |
| tie-breaks after (net, f), so equal-cost paths do not depend on timing | - | OURS |
| the wire's track kept as an interval until the traceback | Fig. 6 | INFERENCE |
| a tile sends itself the search for a farther sub-rectangle at its own f | - | INFERENCE |
| end found by a short circuit through the messages | the idiom of IFS 59 (`Acc = NAcc`) | OURS |
| arrivals taken in at a higher priority | IFS 59 `read_filter` | OURS, after HELD-SOURCE |
| `win(K)`: K nets at once, histories dropped at each batch's end | TR-805 3.1 says GVT serves this; how it was found is not printed | OURS |
| terminate broadcast as one message a node | TR-805 2.3 "broadcast" | OURS |

**Not built.** Concatenating neighbouring narrow tiles for wide wires
(TR-805 2.4): a net wider than one unit may miss a path that needs it;
the tests use width 1. Rip-up and reroute (TR-805 3.3) and lazy
cancellation: the papers name them as future work. An asynchronous GVT.
The `update` message of TR-805 is absent in TR-830's design, which this
follows.

## Running it

    python3 recon/pimos_run.py --n 4 recon/timewarp_router/twr.kl1 \
      recon/timewarp_router/twr_small.kl1 \
      'twr_small:prob(P), twr:route(P,4,tw,R), out:open("r",S), twr:show(R,S,[]), Q=0.'

A line a net: its number, cost and wires (layer, tile, x1, x2, y1, y2); a
line a node: searches evaluated, antimessages, rolled back, sent away.

## Results (2026-12-27, a 4-core cloud host)

RUNS-MATCHES, against what is printed:
- TR-805 Fig. 2 (p. 5 of the PDF): the chain S-A-F-D-T.
- TR-830 Fig. 8 (case A): the later, cheaper arrival cancels TM and TR
  (10,100) and sends TM and TR (10,50).
- Fig. 9 (case B): TR(5,200) after TR(10,100) cancels it and goes on.
- Fig. 10: no rollback when another sub-rectangle is touched.
- "100% wireability ... an optimal path was obtained for each net", "the
  solutions are the same as those when routing sequentially": on our data,
  checked by a separate cell-by-cell search (`twr_data.py`), wire for wire
  the same on 1, 2 and 4 PEs.

ICOT's two industrial data sets are not held, so their tables cannot be
reproduced. Ours (`twr_data1.kl1`) has the 136 nets and 528 obstacles a
layer of DATA1 on a 124 x 124 grid (theirs 106 x 262). Search messages
over the one-PE count (30,349):

| PEs | (a) all at once | (b) one by one | TR-830 Fig. 11 (64 PEs) |
|---|---|---|---|
| 2 | 1.49 | 1.21 | |
| 4 | 2.23 | 1.57 | (a) 2.43, (b) 2.05 |

The order of (a) and (b) is the paper's. **The speedup is not
reproduced**: data1 took 5.0 s on 1 PE and 8.2 s (a), 7.0 s (b) on 4. The
paper's 14-fold on 64 PEs is a property of the PIM/m's costs; `ref/native`
has no timing model, and its messages between threads are dear. The counts
vary from run to run; the routes do not.

**A busy host.** The papers note that the nodes keep about the same pace.
When the host starves one PE's thread, the others speculate far ahead and
the rollbacks multiply (171 million reductions in one run, against 27).
Use `win(16)`, or leave as many cores free as PEs. `--det` does the same
for the same reason.

## Test

`python3 recon/timewarp_router/test_twr.py` (30 checks, about 90 s);
`--quick`; `--inject NAME` for the faults in its header.
