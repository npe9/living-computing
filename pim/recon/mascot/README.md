# MASCOT (RCN-mascot)

**What it was.** ICOT's multiple alignment system for protein sequences
(M. Hirosawa, M. Hoshida, M. Ishikawa, T. Toya, 1991-92), KL1 on the
Multi-PSI. The system is not held; three of its engines are, as separate
IFS programs. `mascot.kl1` puts it together again (OURS code).

**Sources, in git, read on the page:** TR-728 (`lit/trtm/tr0728.pdf`,
English; page numbers below are the ones it prints), TR-725 (Japanese, the
same system), FGCS'92 `92eRERR-7.pdf` pp. 5-6. **Held code called
unchanged:** IFS 76 editalign (`dp_2d_paircost`, `dp_aligned_list3_new`,
`energy`, `rechange_outgap`, their tables), IFS 56 alignsa (`exp_new`),
IFS 55 aligndp (the 3-way DP grid; in the test).

## What is rebuilt, and from where

| Part | Source | Label |
|---|---|---|
| Cluster Analysis: R(i,j,k) from 2-way DP scores, the sorted triplets, four rules | sec. 5 pp. 6-8 | RECONSTRUCTED-FROM-MANUAL; the DP HELD-SOURCE |
| after a combination, a sequence joining two of one inner cluster counts in that one | Fig. 3 draws BLV and FoamyV so | INFERENCE |
| the core of four: two 3-way alignments merged (Fig. 2) | sec. 3 pp. 4-6 | RECONSTRUCTED-FROM-MANUAL |
| in an inconsistent region the DP leaves outer gaps free, the evaluation charges them | only this makes Fig. 2's region the best | INFERENCE |
| or the fourth attached to the first alignment, the better kept | p. 6 | RECONSTRUCTED-FROM-MANUAL |
| 3-way DP as a sweep of planes in a band | - | OURS; the cost is IFS 55's |
| attachments and Inter-cluster Alignment by DP between groups | pp. 3, 6 | RECONSTRUCTED-FROM-MANUAL; the DP HELD-SOURCE |
| temperature-parallel annealing, a temperature a node | sec. 4 | RECONSTRUCTED-FROM-MANUAL; the move and three of the four temperatures IFS 56's |
| Evaluation: conserved residues, the H H C C motif | pp. 3-4, 9 | reduced: one motif, no choice between alignments |

IFS 55's grid makes a process for each of the L1 x L2 x L3 cells. That
runs here for its own demo (57 a side, 42 million reductions) but not for
105 residues, hence the sweep; the test holds the two to the same costs.

## Results (2026-12-27, 4 PEs)

RUNS-MATCHES:
- **Fig. 2**: from the printed Step 0, the marks `1111100001111111111` and
  the Result, letter for letter. Ways (i) and (ii) give the same alignment,
  as p. 5 says.
- **Fig. 3**: the three clusters with every member, each core, each fourth
  core sequence, clusters 2 and 3 combined first, then 1.
- Fig. 2's upper triple, from ICOT's own grid and from the sweep.
- p. 9: Cluster 1's alignment does not change under annealing. (No move of
  one gap improves it; clusters 2 and 3 have a few such moves.)

Findings:
- **The gap cost.** The report does not print it. Fig. 3 comes out whole
  on the printed sequences with 2 to open, 1 a residue, 1 an outer
  residue (FITTED), and with some neighbours. With 4, 1, 0, the default of
  IFS 55, 56 and 76, all is the same but BLV, which goes to cluster 2 by 9
  points in 700. ICOT may have clustered longer sequences: Fig. 4 shows
  "some portion".
- **Fig. 2's lower triple** is not what ICOT's released grid gives for
  those residues: the right half agrees, the left gaps differ, with every
  cost tried. The test starts from the printed one.
- **Fig. 4** (16 sequences) is not reproduced column for column. Our three
  cluster alignments score a little better than the printed ones under the
  same cost (-2117, -2899, -3432 against -2054, -2891, -3381). Of the
  motif H H C C, one H and both C stand in one column over all 16; IAPH18
  is shifted at the other H.
- The annealing is slow, as reported (an hour then). The run above makes 48
  moves a temperature.

## Running it

    python3 recon/mascot/test_mascot.py            # 18 checks, about 2 1/4 min
    python3 recon/mascot/test_mascot.py --quick    # 8 checks

At the Listener, with the modules compiled as the test does:
`mascot_fig4:seqs(Q), mascot:run(Q,{2,1,1},{4,12},R).` The last argument
but one is {rounds, moves a round} of the annealing.
