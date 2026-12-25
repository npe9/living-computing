> **STATUS: UNVERIFIED FINDING AID.** A research agent's plan, 2026-11-16, for
> IBM's 7030 FORTRAN IV and the BSS loader path. Claims are tagged [INK],
> [OCR], [REPO-INK], [DL] or [UNVERIFIED]; only [INK] was seen in a page image,
> and even those must be re-read before they are cited. Re-checked in the ink
> by the main session: C22-6728-1 printed p.241 (generator-deck origin
> "not 1000(10)" is an error; the TOFC memory-address and size fields are for
> the FORTRAN compiler). 7090 material is an ANALOGUE, never the target.

# 7030 FORTRAN IV and the BSS path under MCP: what it takes

Research notes, 2026-11-16. Nothing in the repo was changed. Stretch only.

## 0. Labels used on every claim

| label | meaning |
|---|---|
| **[INK]** | I viewed the page image this session. The printed page is cited. |
| **[OCR]** | Tesseract or a PDF text layer read this session. A finding aid only; numbers in it are unreliable. Example: tesseract gave "38,0" for 38₁₀ on C22-6751 p.24. |
| **[REPO-INK]** | A repo document says it was read in the ink. I did not re-read it. Usually `docs/bss_loader_spec.md` (the "spec"). |
| **[DL]** | Downloaded this session and read or grepped. The local path is given. |
| **[UNVERIFIED]** | My recollection, or a search-engine summary. |

**Pages I viewed in the ink this session:**

- C22-6751 pp.15, 17, 23, 24, 28, 31, 34
- C22-6729 p.7
- C22-6728-1 pp.240, 241
- AD0646577 printed p.46 (PDF 50)
- AD0685715 printed p.79 (PDF 87) and p.89 (PDF 97)

All other C22-6751 pages (1-37) were read in OCR only. The OCR is at
`/private/tmp/claude-501/-Users-npe-src-living-computing/cafb2b5a-a625-41ec-b286-ef7f699a9ef0/scratchpad/f4/o-NN.txt`,
and 200-dpi images of the same pages are at `.../scratchpad/f4/h-NN.png`.

**Downloads** are under
`/private/tmp/claude-501/-Users-npe-src-living-computing/cafb2b5a-a625-41ec-b286-ef7f699a9ef0/scratchpad/`:

| folder | what it holds |
|---|---|
| `dl_cozx/` | `fortran.lst`, and `ibsys.tar.gz` extracted to `x/` |
| `dl_bs/` | the 7090 manuals |
| `dl_allen/cgo.pdf` | Allen's CGO 2003 keynote |
| `dl_osti/` | the three LASL decks |

---

## 1. BSS: the 7030 format and loader, what the repo has, what is missing, and the 7090 analogue

### 1.1 What IBM's documents say

The repo's `docs/bss_loader_spec.md` is thorough and page-cited. I re-derived nothing from it, and everything in 1.1 is **[REPO-INK]** unless marked otherwise.

**Two programs (C28-6379-0 p.3).**
- MCP's *resume load* program, with the loader as a subroutine.
- The *BSS processor*. In a FORTRAN environment it runs first as "a preprocessor to the MCP loader". It assigns storage, fetches library routines from disk, resolves transfer vectors, builds the relocation tables, prints the storage map, and passes control to resume load.

**Two ways to reach BSS (C28 p.7).**
- As the last link of the FORTRAN chain.
- Alone, through `B TYPE,GO,FORTRAN`.
- The March 1963 listing implements the second: job control rewrites a GO job's chain name FORTRAN as `BSS` (L p.271 ll.46-50). I confirmed the code lines in `decks/mcp_bootstrap_p271.strap` ("INTERPRET GO, AS CMPILGO,... AND FORTRAN AS BSS") **[REPO transcription, checked against print by the suite]**.

**The chain as printed.** C22-6729 p.7, Fig. 1, the bottom table **[INK]**:

| request level | MCP chain |
|---|---|
| FORTRAN IV | LPC, STRAP, LPC, BSS |
| SMAC II | LPC, STRAP, LPC |
| SMAC I | PPC, STRAP, LPC |
| STRAP | STRAP |

- "LPC" is spelled out on the diagram's side bar as "LANGUAGE PROCESSOR COORDINATOR".
- "PPC" is not expanded anywhere on the page.
- So BSS is the fourth link of a FORTRAN chain, and only of that chain.

**Card classes.**
- The March 1963 loader (`ATBL`) has 15. The 1964 manuals have 18, adding the relocatable octal cards K, A and Z. The spec's §3 table covers both.
- Card formats used by FORTRAN, cross-checked in C22-6751 App. A pp.32-34 (p.34 **[INK]**: FORTRAN Branch card, cols 1-5 ID / sequence / checksum / bit count, cols 6-72 unused):
  - FORTRAN Program card 5,6,7,9
  - Common Definition 5,7,8,9
  - Relocatable Instruction 5,7,9
  - Relocatable Data 6,7,8,9
  - FORTRAN Branch 5,6,7,8,9
- Relocation bits: `0`, `1xa0`, `1xa10`, `1xa11i`. The listing sides with C28 against C22-6728 (spec C2).

**The object-module ABI** (C22-6751 ch.13; p.31 **[INK]**).

The deck holds, in order (p.30, OCR):
1. a program card;
2. common definition cards ("vital that the original ordering ... be preserved");
3. relocatable instruction and data cards.

The transfer vector:
- Cell 0's first 18 bits are its length.
- Cells 1.. hold A8 names.
- The calling form is "`SIC,$X15` / `B, name`".

Arguments are words of `VF,a1;VF,a2` after the call (p.31 **[INK]**):
- a1 is the argument's address.
- a2 is the array base, or a1 again for a scalar.
- Example: `CALL JOE(... A(1,2,2))` → `VF, A+8.0; VF, A`.

Index registers: "A FORTRAN-coded subprogram always saves all 16 index registers upon initial entry" (p.31 **[INK]**).

Appendix C's hand-written STRAP subprogram (p.34 **[INK]**) uses a different calling form: `CNOP / LVI,$15,$+1.0 / B,SIN / VF,ZERO / VF,ZERO`.

- That is a second calling form inside the same manual (repo issue D-2). It is also seen in AD0642331 (repo, OCR) and in LA-3629 (census, WEB).
- Both forms leave the return in $X15.
- **Open question for the plan:** which form the compiler emitted. p.31 says "The formal instructions passing control must be: SIC,$X15; B,name" **[INK]**.

**Storage layout** (C28 pp.7, 9; spec §6.5; **[REPO-INK]**):
- Subprograms are placed consecutively from 33.0, with library routines above them.
- Blank common is highest, and named commons sit below it.
- The relocation table is at the base of blank common.
- C28 p.17's Example 4 map was checked octal-for-octal in the spec. It names the library pieces `FISIP*`, `IOCS*` (3037₈ = 1567 words), `SPTXT*` (an entry point of IOCS*) and `UST*`.

**Segmentation.**
- Covered by C28 pp.10-14 and C22-6751 App. D p.35 **[OCR]**.
- NODE cards define the segments, with up to 99 in all and 8 resident at once.
- A primary segment holds MAIN, FIOD, the library and the link program.
- BSS phases 1-8 build a node table; a run-time *link program* calls the loader.
- C28-6379 p.2 says this part was written by NWL Dahlgren **[REPO-INK]**.

### 1.2 What the repo already implements (read from the code and NEXT.md)

**MCP's loader** (L pp.320-334) is transcribed bit-exact, except printed **p.329**, which is missing from the scan. Since R0.3 (2026-11-16) a **RECONSTRUCTION** of it, `decks/mcp_p329_reconstruction.strap`, fills the 34 words; it is used only where a caller asks (`mcp_image.pages(..., p329=True)`).

**Run on the model** (`tests/gen_loader_deck_tb.py`; NEXT.md "BSS ON MCP'S LOADER -- done to the subprogram end, 2026-11-12"):

| mode | what it runs |
|---|---|
| `""` | absolute deck: origin, flow, zero, partial, branch, sequence and checksum |
| `rel` | PUNREL with an O card: relocatable instruction and data cards, codes `1000`/`1010` |
| `fortran` | the FORTRAN program, common definition and branch cards, each giving return code 4 outside a BSS job, as predicted |
| `bss` | a FORTRAN subprogram with three named commons plus blank common, loaded through `AFPCRD` with a **driver-built (RECONSTRUCTED) relocation table**. Codes `1x a10` and `1xa11i`, nonzero data-card loading bases, and `ARNRM2`'s transfer-vector transmit and branch return all ran. |

**STRAP II.** The host STRAP II (`strap/strap2/`, `punch.py`) punches the BSS cards: PUNREL stages 1-3, PUNFPC, ENTER, PUNCDC, COMBLOCK, SLCRCOM, FEND. `tests/check_strap2_punch.py` checks them, and grep confirms all of these names in `strap/strap2/`.

**Run since (R1, 2026-11-16):** modes `bss2` and `bsslib`. A second subprogram with `SRNXAD` ≠ 0, both from TWS (`AREADS`, p.327 ll.11-22) and as a library entry, with the loader handing the next read to resume load. See R1's status below.

**Run through the reconstructed p.329 (R0.3, 2026-11-16):** mode `octal`, C, P and D cards. The results test the reconstruction, not IBM's page.

**Not run:**
- K, A and Z cards, which are absent from the 1963 loader.

### 1.3 What is missing for BSS

**(a) The BSS processor itself** (spec §6, §7.4).
- **R2a BUILT 2026-11-17** (single segment): `decks/bss_7030.strap`, RECONSTRUCTION; the record is under R2 below.
- **R2b, table half, RUN 2026-11-17:** its relocation table is read by MCP's own resume load and loader, which load Example 4 as p.17 lays it out (`tests/check_bss_mcp_load.py`); record under R2.
- **R2b, job half, RUN 2026-11-17:** `B TYPE,GO,FORTRAN` through MCP's own job control into KSILO, then YC4INT, WJC4G and resume load load the BSS processor from its type area, and BSS runs under MCP and prints p.17's map (`tests/check_bss_mcp_go.py`); record under R2.
- **R2b, printer path and `$EOJ`, RUN 2026-11-18:** behind the deck's switch SPRSW, BSS prints each map line through `$SPR`: the call traps IF, and MCP's own tentacle setup (p.117 ll.36-48, p.118) and print program CSTART (p.203) move all 12 lines into the output buffer X as six-bit BCD, row for row p.17. BSS then leaves by `$EOJ` into MCP's YC4NO and reaches YC4B3 (p.274). The IF analyzer's PP half and MCP's return routine are SCAFFOLD; record under R2.
- **R2b, `$EOJ` past YC4B3, RUN 2026-11-18:** YMPFCH fetches the `$EOJ` program back. The `$FETCH` is a stub over a core image of pp.381-439. From there IBM's code runs p.381 -> YC4INT -> YLASTC -> p.397. **Since 2026-11-18 (later)** SYSMOD is 10, bypass, as a real IPL leaves it, so p.397 l.6 goes to TJUNAS -> YL1 -> YIODSO -> YRDFSO -> YPPID4, and the run stops at YPPID4's `$FETCH` of `))))))))`. The overlap path (SYSMOD 00, as assembled) stops at TASIGN. Record under R2.
- No code survives in any deck. The repo grep is in spec §7.4, and I agree with it.
- It must be RECONSTRUCTED from C28 pp.7-14:
  - the card scan;
  - the three intermediate tables (Figs. 1-3);
  - matching and library fetch;
  - allocation;
  - the relocation table (Fig. 4);
  - the map print;
  - messages pp.22-23;
  - segmentation phases 1-8;
  - the link program.
- Gaps G5-G11 in the spec are exactly what a reconstruction must CHOOSE: TWS layout, library type-area form, link-program encoding, link-table mask, node-table encodings.

**(b) The library on disk.** BSS fetches "from the FORTRAN library on disk".
- The listing reads a library entry by a 36-bit `LB`-prefixed type-area name (spec G7).
- No such type areas are in `strap/prosa.py` or `prosa_dict.py`. I checked by grep: no FORTRAN, BSS, LPC or LFORTRAN.

**(c) Printed p.329**, needed for P and D cards, hex A-F, and short C cards. **RECONSTRUCTED (R0.3, 2026-11-16)**; a second copy (F3) is still the way to replace it with IBM's code.

**(d) The MCP choice** (spec G2): the 1963 listing (15 classes) or the 1964 manuals (18 classes, plus "set blank common to +∞"). This is the owner's decision.

**(e) The front end that feeds BSS a real job.**
- E2 (operator START), E3 (a file-backed reader) and E4 (a first job) are **not done**.
- MCP idles polling for a JOB card (`programming_environment.md`; boot_plan.md l.2358-2386).
- Until then every loader run is a testbench driving the loader's calling sequence directly.

### 1.4 The 7090 analogue: FORTRAN II Monitor "BSS Control", not IBLDR

**The name.** "BSS" is a 709/7090 FORTRAN II Monitor term ("BSS Control", "BSS loader" in R23-9673 [DL]). That the 7030 *inherited* the name, and that it expands the same way ("Binary Symbolic Subroutine" is C28-6379's expansion as the task gives it), is my **inference** from the shared name and function.

**The direct analogue is the FORTRAN II Monitor's BSS Control record.** Its source survives:

- **Source** [DL]: `scratchpad/dl_cozx/x/FORTRAN/9F07.fap` (3920 lines in all: DEBUG plus BSS Control plus Library Search; by the TTL lines in `fortran.job`, 17432 / 20189 / 21062 / 22268, BSS Control is about 870 lines and Library Search about 1,200; title "32K 709/7090 FORTRAN MONITOR DEBUG, BSS CONTROL AND LIBRARY SEARCH"), and its twin `9F32.fap`.
  - Inside `fortran.job`: "RECORD 8 OR 33 BSS CONTROL" and "RECORD 9 OR 34 LIBRARY SEARCH".
  - Processor 7090-FO-928, version 3, mod level 35.
  - From `http://www.bitsavers.org/bits/IBM/www.cozx.com/709x/ibsys.tar.gz`, verified to download, and its assembled listing `.../709x/fortran.lst` (7.0 MB, verified).
  - The tarball's README: "gleaned from the IBSYS tapes from Paul Pierce's web site".
- **Internals manual** [DL]: *Programming Systems Analysis Guide, 709/7090 32K FORTRAN*, R23-9673 (1961), `http://www.bitsavers.org/pdf/ibm/7090/R23-9673-FortranAnalysisGuide_1961.pdf`, 133 pp, text layer.
  - It is the 7090 member of the same "Analysis Guide" series as the lost 7030 FORTRAN Analysis Guide (C22-6728-1 p.7, repo OCR).
  - Its "BSS CONTROL RECORD (RECORD 7 OR 43)" section: the guide says 7/43, the mod-35 source says 8/33. Cite each to its own source.

What R23-9673 says BSS Control does [DL, text layer]:
- It accepts column-binary cards (A2), FAP or FORTRAN binary from tape (B3), and library subroutines (A1).
- It "peels off" transfer vectors.
- It keeps a table of BCD program names, a *missing-subroutine table* and a transfer-vector table, together called "the Snapshot".
- It searches the library (up to two passes) for the missing names.
- It saves relocated programs on B1, then rewrites "the Transfer Vector table ... to TTR's with their proper relocated addresses".
- It handles CHAIN (overlay) jobs.

The source shows the card handling [DL, 9F07 / fortran.job l.20189ff]:
- A word count is held in 9L.
- Program, absolute and control cards are flagged in the 9-row bits.
- A control card carries the program break and COMMON.
- Relocatable cards carry relocation bits in 8L/8R.
- The program card carries the program name.
- There is a 50-entry missing-routine limit (`NMMSP EQU 50`).
- The checksum code is commented out in mod 35.

**How it matches the 7030 BSS** (structural, labelled ANALOGUE):

| 7090 FORTRAN II BSS (R23-9673; 9F07) | 7030 BSS (C28-6379; C22-6751) |
|---|---|
| program card per subprogram, names, program break, COMMON size | FORTRAN Program card (size, blank-common size, up to 9 entries) |
| transfer vector of BCD names at the start of each program | transfer vector of A8 names at cell 1, length in cell 0 |
| missing-subroutine table → library search | third-table names matched against first-table entries → library fetch from disk |
| TV entries replaced by `TTR` to the relocated address | third-table word 2 "replaced by a branch; NOP to the absolute transfer address" (C28 Fig. 3) |
| COMMON at the top of storage | blank common highest, named below (named common is new in 7030 FORTRAN IV, C22-6751 App. B p.34 [INK]) |
| relocated programs staged on tape B1, then an absolute load | subprograms staged on disk (TWS), relocation tables in core, MCP resume load reads them |
| CHAIN jobs (tape links) | NODE segmentation with a run-time link program |

**IBLDR** (the IBJOB loader, 1962-63) is the later 7090 design.
- It is the closer analogue for **segmentation only**.
- *IBJOB Processor: Overlay Feature of IBLDR*, C28-6331 (May 1963) [DL, OCR of pp.1-4], `http://www.bitsavers.org/pdf/ibm/7090/C28-6331_IBLDR_overlay_1963.pdf`:
  - "main link" resident with "the Overlay subroutine and the tables";
  - "dependent links" overlaid by "logical origin";
  - induced only by a CALL to a deck in a non-resident link.
- That is the same tree-of-segments model as 7030 NODE/primary segment/link program, and it is contemporary.
- **IBLDR's own source is NOT in the cozx tarball.** `IBJOB/ibjob.map` only names records IBLDRM..IBLDRS and calls the loader (grep [DL]).
- A lead: Paul Pierce's tape `ST470-1` ("Symbolic Input Tape #1(A) IBSYS, IBJOB, IOCS, EDITOR", `http://www.piercefuller.com/oldibm/709x/tape/st470-1.html`, page verified; contents not inspected).
- IBLDR's binary-deck format (control dictionary etc.) is **[UNVERIFIED]**. C28-6275-2 (`.../7090/C28-6275-2_7090_IBJOB.pdf`, downloaded, no text layer) was not read.

**Verdict.**
- Model the 7030 BSS processor's *flow* (scan, missing table, library search, TV patch) on FORTRAN II BSS Control, whose source can be read line by line.
- Model the *segmentation and link program* on IBLDR Overlay where C28-6379 is silent.
- Every borrowed choice gets a label: ANALOGUE: 7090 FORTRAN II 9F07, or ANALOGUE: C28-6331.

---

## 2. FORTRAN IV: language, compiler structure, library, analogues

### 2.1 The language C22-6751 defines

**Statement format** (p.5 [OCR]):
- 72-column records, up to 9 continuations;
- "C" in column 1 marks a comment;
- labels of fewer than 6 digits;
- blanks are ignored outside Hollerith.

**Types and constants** (pp.5-6 [OCR]):
- Integer, real and logical types, with explicit type statements.
- Integer constants have 1-11 digits.
- Real constants have fewer than 15 digits.
- Arrays have up to 3 subscripts, in the restricted forms `c*v±c'`.

**Expressions** (p.6 [OCR]): no mixed mode. A real may enter an integer expression only as a function argument; an integer may enter a real expression only as an argument, subscript or exponent.

**Statements** (pp.7-21 [OCR]):
- Logical operators and the relations `.GT. .GE. .LT. .LE. .EQ. .NE.`.
- `IF(t)S`, the logical IF. The arithmetic IF is still accepted "without flow analysis" (p.34 [INK]).
- GO TO in its unconditional, computed and assigned forms, plus ASSIGN.
- DO with nesting rules; CONTINUE, PAUSE, STOP, RETURN, END.
- I/O (Ch.5, p.10 [OCR]):
  - `READ f,list`, `PRINT`, `PUNCH`;
  - `READ(u)`, `WRITE(u)` (binary);
  - `READ(u,f)`, `WRITE(u,f)`;
  - END FILE, BACKSPACE, REWIND;
  - FORMAT with E/F/I (H, A, X, / and others on p.11-12, OCR).
  - A FORMAT may be an array read at run time (p.11 [OCR]).
- Subprograms (pp.14-18): FUNCTION (typed), SUBROUTINE, CALL, EXTERNAL; statement functions.
- Declaratives (pp.18-20): DIMENSION with variable dimensions, EQUIVALENCE, COMMON (blank and `/name/`), INTEGER, REAL, LOGICAL, FREQUENCY.
- DATA and BLOCK DATA (pp.20-21).

**Built-in (in-line) functions** (p.15 Fig. 2 [INK]). There are 21, and the system "has the capacity for more":
- ABS, IABS, AINT, INT, AMOD, MOD;
- AMAX0, AMAX1, MAX0, MAX1, AMIN0, AMIN1, MIN0, MIN1;
- FLOAT, IFIX, SIGN, ISIGN, DIM, IDIM;
- SQRT, which is listed among the open functions.

**Closed library functions** "among those distributed" (p.17 [INK]): ALOG, SIN, COS, EXP, ATAN, TANH.

**Data representation** (pp.23-24 [INK]):
- Real: a normalized float, with a 12-bit signed exponent in bits 0-11, a 48-bit fraction in 12-59, the fraction sign at 60, and 3 flag bits unused.
- Integer: an unnormalized float with exponent fixed at 38₁₀. The diagram's ruler reads 0, 10 11 12, 49 50, 60 63, with the binary point at 49/50, so the integer occupies fraction bits 12-49 (38 bits, matching the exponent) and bits 50-59 are an empty fraction tail. It "enables the floating point instruction set to be used". Integer multiply therefore needs double-precision ops (p.24).
- Logical: bit 59, operated on "principally by CONNECT instructions".
- Zero fractions with different exponents must compare equal (p.24).

**Differences from 709/90 FORTRAN II** (App. B p.34 [INK]).
- Changes:
  - logical IF;
  - generalized I/O;
  - sense lights and switches dropped;
  - EQUIVALENCE may not reorder COMMON;
  - unified function naming;
  - B/F modal punches dropped;
  - no implicit multiplication.
- Additions:
  - type statements;
  - logical and relational operators;
  - EXTERNAL;
  - named COMMON with dimensions;
  - variable DIMENSION;
  - DATA.

The 1961 bulletin J28-6127 (CHM 102634362) [DL text layer, repo copy `docs/chm/102634362.pdf`] says 7030 FORTRAN compiles FORTRAN II programs "without change ... as long as they use only the FORTRAN II language described in 709/7090 Reference Manual, C28-6054-2".
- So IBM itself defined 7030 FORTRAN against 7090 FORTRAN II.
- That is the strongest licence for using the 7090 FORTRAN II manual and compiler as the structural analogue.

### 2.2 The job interface: what MCP sees

**Control cards** (C22-6751 p.28 [INK]):

- `B JOB, id` and `B TYPE, COMPILE|COMPILGO|GO, FORTRAN`.
- `T SUBTYPE, deck-description, list-option, punch-option`.
- Deck descriptions:
  - `FORTRAN`;
  - **`A1` "SMAC source statements"**;
  - `STRAP` "STRAP II code";
  - `BIN`;
  - `DATA`;
  - `FIOD` "unprocessed FORTRAN-oriented IOD deck".
- List options: `LSTRAP`, null, `NOLIST`. Punch options: `PBIN`, `NOPUN`, null.
- The FIOD subprogram must be first and ends with END in column 10 (p.28).
- IOD naming (pp.25-26 [OCR]):
  - **The programmer** punches the unit number followed by `B` (binary: disk or binary tape) or `D` (decimal: printer, decimal tape, pseudo-IODs). The NWL deck's `2D` and `12B` show this.
  - **The compiler** only prefixes `K` to an alphabetic IOD name, and deletes the exit field ("by STRAP time, it will be void").
- After compilation the processed IODs come back as binary input, with STRAP adding two fields (p.29 [OCR]).

**Termination** (p.23 [INK]):
- A main-program RETURN, end of data, or PAUSE plus operator action is a "good stop".
- STOP, a bad I/O operation, or PAUSE is a "bad stop" with a dump.
- Both return to MCP.

**Interrupts** (p.23 [INK]):
- "The Stretch Compiling System inserts a call to an initializing routine as the first executable statement of each main program". It is fetched from the library and sets the FORTRAN mask and a Program Table of Exits in $X15's refill field.
- All object I/O goes through "the Input-Output Control Subroutine (actually a whole family of library subroutines linked in a fairly complex fashion)". It issues `$CHEX` dynamically on first use of each IOD, and its I/O Table of Exits sits inside IOCS.

**What real decks show** [INK]:
- AD0646577 printed p.46 (NWL, 1967): `T SUBTYPE,FIOD` / `B 2D IOD,$READER` / `B 3D IOD,$PRINTER` / `B 5D IOD,TAPE,,,,EVEN,,SAVE` / `B REEL,PUL` / `B 12B IOD,DISK,,,2899` / `B 10B IOD,DISK,,,101` / `END` / `T SUBTYPE,FORTRAN,LMAP,PBIN`, then a main program with COMMON, EQUIVALENCE, EXTERNAL and computed GO TO.
- AD0685715 printed p.89: `T SUBTYPE,FORTRAN,LMAP,LSTRAP` and a subroutine with named `COMMON /MTXCOM/`.
- **`LMAP` is not among the list options of C22-6751 p.28 (May 1963).** The DTIC decks (1966-68) target a later compiler release. Expect other differences.
- AD0685715 printed p.79 (PDF 87) is a hand-written STRAP subprogram (symbolic only, no object column).
- **No compiler-generated STRAP (LSTRAP output) was found.** This is a *weak* negative:
  - I scanned five DTIC reports (AD0685715, AD0642331, AD0646577, AD0663887, AD0665291) and the three LASL decks.
  - The scan was a regex over poor OCR text layers, needing at least 3 STRAP tokens per page.
  - It hit only AD0685715 PDF pp.87, 88 and 93, and I viewed only p.87.
  - Re-check by eye before relying on it.

### 2.3 What the compiler's structure must have been

**Evidence, strongest first.**

1. **C22-6729 p.7 Fig. 1 [INK]** is the whole compiling chain:
   - One box, "PROCESSOR (SMAC AND FORTRAN IV)", holds PH3 SYNTAX (FORTRAN IV input), then PH2-1 DATA GLEAN (SMAC II input enters here), then PH2-2 EXPANSION / PH2-3 INDEXING, then PH1 EXPANSION (SMAC I input enters here).
   - It sits beside "LPC (LANGUAGE PROCESSOR COORDINATOR)" and feeds STRAP II, which produces LISTING and BINARY.
   - So FORTRAN IV is the top level of a three-level macro-language processor:
     - level 3 is FORTRAN;
     - level 2 is SMAC II (data glean, expansion, indexing);
     - level 1 is SMAC I (macro expansion into STRAP).
   - The output is STRAP II source, which is then assembled.
   - The SUBTYPE deck description "A1" (p.28) fits a language-level name for SMAC I. That is my inference; "A2" for SMAC II is not printed.
2. **C22-6728-1 pp.240-241 [INK]**, UPDATE-30's Generator Librarian, describes the processor's data:
   - "four generator libraries: LFORTRAN, LPASSONE, LPASSTWO, LSMACONE", each with a table of contents type area (TFORTRAN, TPASSONE, TPASSTWO, TSMACONE).
   - "the table of contents ... is used by compilers to locate generators for expansion of FORTRAN and MACRO statements".
   - "Generator libraries are composed of variable length blocked records, each generator being a record ... blocked in memory image form".
   - The TOFC is three-word entries, one per statement in the library: name; record number (bits 0-17 of word 2) "to be used for ZTAKE by the librarian or the compiler"; sort field; control bits.
   - "The memory address field is used only during compilation by the FORTRAN compiler. The size field is created by the librarian for use by the FORTRAN compiler."
   - Control bits 1.52 and 1.53 (synonyms) are "tested by ... the FORTRAN compiler". That sentence is on p.242, which I read in OCR only (it prints "1.63"), so it is **not [INK]**.
   - At most 300 entries per library.
   - Generator binary decks: the origin must be 1000₁₀ ("Origin out of range (not 1000(10))"), and flow cards range 1000-3045₁₀.
   - **Therefore FORTRAN statements were expanded by binary generators kept on disk, as in SMAC I.** The FORTRAN compiler is a generator-driven macro compiler, not a hand-coded translator.
   - The four libraries map plausibly to PH3 (LFORTRAN), PH2's passes (LPASSONE, LPASSTWO) and PH1 (LSMACONE). That mapping is **inference**.
   - **Note for `docs/smac_7030.md`:** its CHOSEN "each generator is assembled at origin 0" conflicts with p.241's generator-deck origin 1000₁₀. This needs a reading of whether that origin is a word address and whether it is the load or the assembly origin.
3. **C22-6728-1 p.208 [OCR]**: "When FORTRAN, Autocoder, or STRAP II is the first processor in the chain, input must be requested from system input."
4. **J22-6532 (repo)**: "The 7030 Fortran processor will translate Fortran statements to SMAC statements" (census, REPO-OCR).
5. **Allen.**
   - Allen 1981 (IBM JRD 25(5), pp.535-548) was **not retrieved this session**. The repo says it reads "The system was not a success; compilation time was unacceptable" (`archival_inventory.md` l.1818-1822, marked read). The task's "Autocoder-like IL ... macros for a macro assembler" paraphrase is **[UNVERIFIED by me]**.
   - What I did retrieve [DL `dl_allen/cgo.pdf`, Allen's CGO 2003 keynote, `https://cgo-conference.github.io/cgo2003/keynote/FranAllenCGO.pdf`]:
     - a "Stretch-Harvest Compiler" diagram: Fortran / Autocoder / ALPHA translations to IL, then OPTIMIZATION, then REGISTER ALLOCATION, then ASSEMBLER, then object code;
     - and the line **"Stretch compiler for Fortran replaced with simpler, faster compiler"**.
   - **Two readings, not decided** (see Q1):
     - (a) The generator chain *is* Allen's Stretch(-Harvest) compiler as shipped, and the "simpler, faster compiler" that replaced it came later and is undocumented. It may be what compiled the `LMAP`-era decks. For this reading:
       - the task's paraphrase of Allen ("emitted macros for a macro assembler");
       - Autocoder named as a chain processor on C22-6728-1 p.208 [OCR];
       - "compilation time was unacceptable" (repo quote), which fits a multi-phase chain.
     - (b) The chain *is* the simpler replacement, and the IL/optimizer compiler never shipped. For this reading: the CGO diagram's IL → OPTIMIZATION → REGISTER ALLOCATION pipeline looks nothing like Fig. 1's syntax/glean/expansion/indexing phases.
   - **Either way the plan stands.** The C22-6729/C22-6728-1 chain is the only documented IBM design, so it is the reconstruction target.

**Consequences for a reconstruction.**
- The 7030 FORTRAN IV to rebuild is: a **PH3 syntax phase** turning FORTRAN statements into SMAC II-level statements; **PH2** data glean (symbol, storage and COMMON/EQUIVALENCE allocation), expansion and indexing (subscript and DO index-register assignment, plausibly where Stretch's index registers were allocated); then **PH1 SMAC I expansion** to STRAP II text with PUNREL/PUNFPC/ENTER/PUNCDC/COMBLOCK/FEND.
- The generators live in LFORTRAN/LPASSONE/LPASSTWO/LSMACONE on PROSA, addressed through TOFC/ZTAKE.
- The repo already has SMAC I's Generator Language and a 7030 SMAC that compiles generators (`docs/smac_7030.md`). That is the right substrate.

### 2.4 The library the compiler needs

**From the 7030 sources:**
- Initializing routine: mask, Program Table of Exits, correction routines (p.23 [INK]).
- IOCS family: format conversion E/F/I/A/H/X; list I/O; binary blocked tape and disk I/O; decimal unblocked tape (1-17-word records, p.26 [OCR]); system reader, printer and punch; END FILE/BACKSPACE/REWIND on tape, and on disk as a pseudo tape mark, previous record and first arc (p.27 [OCR]); dynamic `$CHEX`.
- Closed math: ALOG, SIN, COS, EXP, ATAN, TANH (p.17 [INK]).
- Exponentiation (`**`) and integer multiply helpers (p.24 [INK] implies them).
- Termination and dump paths into MCP: `B,$MCP` / `,$ABEOJ` (App. C, p.35 [OCR]).
- The BSS link program for segmented jobs.

Names seen in C28 p.17's map **[REPO-INK]**: `FISIP*` (7 words, perhaps the initializing routine; name-based inference), `IOCS*` (1567 words), `SPTXT*`, `UST*`.

Partial primary sources in the repo: C22-6578 §4.9-4.11 math routines; CHM 102633965 and 102633957 (repo-listed).

A **find lead**: CHM 102663031 "includes an 'IBM 7030 FORTRAN IV Library Subroutines, System Bulletin'" (`archival_inventory.md` l.1809-1811, repo; not scanned).

### 2.5 7090 analogues, verified to exist (bitsavers checked 2026-11-16 by directory listing)

All are under `http://www.bitsavers.org/pdf/ibm/7090/` unless another location is given.

| piece | file | why it matters | status |
|---|---|---|---|
| FORTRAN II language | `C28-6054-4_7090_FORTRANII.pdf`, `C28-6054-5_FORTRANII_Apr64.pdf` | J28-6127 names C28-6054-2 as the compatibility baseline | listed; not read |
| FORTRAN II operations (monitor, BSS decks) | `C28-6066-6_FORTRANII_oper.pdf` | user-level BSS deck and control cards | downloaded (`dl_bs/`), no text layer, not read |
| **FORTRAN II internals** | `R23-9673-FortranAnalysisGuide_1961.pdf` | the same Analysis Guide series as the lost 7030 one: monitor, BSS Control, sections I-VI, library, generated tables | **[DL]**, text layer, BSS section read |
| **FORTRAN II source** (7090-FO-928 v3 m35) | `http://www.bitsavers.org/bits/IBM/www.cozx.com/709x/ibsys.tar.gz` → `FORTRAN/9F*.fap`, `library.job`; listing `.../709x/fortran.lst` | compiler 35,099 lines (9F13 11,691; 9F18 7,457; 9F22 3,664; 9F23 6,820; 9F30 5,467); BSS Control 3,920; FAP 10,823; library 9,292 lines (math, complex, double, I/O: 9IOH, 9IOS, 9IOB, 9CHN, 9XIT ...) | **[DL]**, measured with `wc` |
| FORTRAN II I/O package | `J28-6190-3_FORTRAN_II_IOPkg_Apr66.pdf` | I/O library structure | listed; not read |
| FORTRAN IV (IBJOB IBFTC) language | `C28-6274-1_7090_FORTRANIV.pdf`, `C28-6274-2_FORTRANIV_Jun64.pdf`, `C28-6390-3_v13_F4_Apr66.pdf` | the contemporaneous FORTRAN IV dialect | listed; C28-6274-1 downloaded, no text, not read |
| **IBFTC source** | same tarball, `IBFTC/*.map` (7 sections, 55,304 lines) and `IBFTC/rtl/` (97 `.map` routines, 18,749 lines) | a second structural model, closer in date and language | **[DL]**, measured |
| IBJOB, IBLDR | `C28-6275-2_7090_IBJOB.pdf`, `C28-6389-1_v13_IBJOB_Jun65.pdf`, `C28-6331_IBLDR_overlay_1963.pdf` | loader and overlay | C28-6331 read pp.1-4 OCR; others not read |
| IBSYS analysis | `C28-6299_IBSYS_PgSyAn_Feb63.pdf` | supervisor internals | listed |
| IOCS | `C28-6100-2_7090_IOCS.pdf`, `9IOCS_Study_Guide_Mar62.pdf` | — | listed |
| FAP, MAP | `C28-6235-*`, `C28-6311-*`, `C28-6392-*` | macro assemblers that FORTRAN fed | listed |
| CUC FORTRAN IVA design workbook | `http://www.bitsavers.org/pdf/ibm/7094/CUC_FORTAN_IVA_System_Design_Workbook_1963.pdf` | a 1963 compiler design document | listed; not read |
| Paul Pierce tapes | `http://www.piercefuller.com/oldibm-shadow/709x.html` | IBSYS/IBJOB/IBFTC symbolic tapes (possible IBLDR source on ST470-1), SHARE "Yale" distribution tapes 29-3542 | page verified; contents not inspected |

**Which analogue for what.**
- **FORTRAN II** (9F, R23-9673) for the BSS flow and for the language baseline IBM named.
- **IBFTC/IBLDR** for FORTRAN IV dialect points (typed functions, logical IF, named COMMON, DATA) and for overlay.
- **Neither** for compiler architecture. The 7030 compiler was a generator/macro chain, unlike both 7090 compilers (FORTRAN II's six hand-coded sections; IBFTC emitting to IBMAP).

---

## 3. A staged plan

**Ordering principle.** Find first. Then make the BSS and runtime path run with STRAP-coded and hand-written subprograms, which needs no compiler. The compiler comes last, because it depends on everything else.

**Sizes** are in pages of source documents to read and rough 7030 words of code.
- The 7030 sizes are scaled from analogues and from C28 p.17.
- The 7090 counts are lines of FAP, not 7030 words. Use them as ratios only.

### F: find, in parallel with everything; it never blocks R

| # | lead | ask for | source of the lead |
|---|---|---|---|
| F1 | CHM 102663031 | scan; holds "IBM 7030 FORTRAN IV Library Subroutines, System Bulletin" | `archival_inventory.md` l.1809 (repo) |
| F2 | CHM 102665489 | the other copy or edition of C22-6751; compare for LMAP and later options | `chm/README.md` l.362 (repo) |
| F3 | IBM Corporate Archives, NARA RG 457 | the FORTRAN and SMAC Analysis Guides (named, C22-6728-1 p.7), the FORTRAN compiler, the BSS listing; Allen's final Stretch-Harvest report to NSA | census §5 (repo) |
| F4 | NWL Dahlgren (now NSWCDD) | the BSS segmentation code: C28-6379 p.2 credits NWL; the DTIC decks are NWL's | C28 p.2 [REPO-INK] |
| F5 | MITRE archives | the "7030 Facility Manual" (Aug 1965), cited by AD0642331 | dtic README (repo) |
| F6 | BYU ("SOS" and updated FORTRAN), LRL (Livermore FORTRAN) | listings or tapes | census, unverified |
| F7 | Paul Pierce SHARE "Yale" tapes | grep for STRAP-1, the 7030 simulator or any 7030 FORTRAN item; they run on existing 7090 emulators | page verified; content unknown |
| F8 | Allen 1981 | get the text and quote it exactly, in place of paraphrases | not retrieved |

### R0. Prerequisites outside FORTRAN (already on the road; the FORTRAN path cannot run under MCP without them)

- **R0.1** E2 operator START, E3 a file-backed card reader, E4 a first (non-BSS) job.
  - `programming_environment.md`. Oracle: MCP's own console and print text.
- **R0.2** The MCP version decision, 1963 or 1964 (spec G2). It fixes K/A/Z, +∞ blank common and message texts. Owner's call.
- **R0.3** Printed p.329, reconstructed (34 words at fixed addresses, spec §7.2), or found (F3).
  - Oracle: 6728-0 p.85 chart and C28 pp.4-5, with existing labels fixing the entry addresses.
  - **STATUS 2026-11-16: NOT FOUND; RECONSTRUCTED.** The record follows.
#### R0.3, the record (2026-11-16)

- **Searched, not found.** The volume-1 PDF and both OCR texts (no TA00044x-49x serial, no `22LOADER` p.329 card); C22-6728 and -1 (prose and charts, no code); C28-6379-0 (card formats); `docs/chm/README.md` and `archival_inventory.md` (no other edition held). F3 (IBM Archives, NARA RG 457) is outside the repository.
- **Reconstructed**, labelled RECONSTRUCTION: `decks/mcp_p329_reconstruction.strap`, 49 statements, 68 half words, 235112.00-235153.40. Its header lists the pages read in the ink (L pp.327 ll.32-50, 328, 330, 331 ll.1-23; 6728 p.85 and Figure 42; C28 pp.4-5, 21; 6728-1 p.94 as an analogue) and says, line by line, what is CITED and what CHOSEN.
  - CITED: the span and its fall-through ends; the eight addresses AOIGN3, AOIGN1, AOCTH1, AOCTL6, APCARD, APCRD2, APCRD4 and APCRD4+1.; that the page names AOCT4A, AOCTH2, APCRD5, ADCRD1, ADCRD2, AERR6, AERR7 and APT168 (`check_never_used_symbols.py`'s ABSENT list).
  - CHOSEN: every instruction. Each has its reason in the deck.
- **What the landed pages force** (the deck's (a)-(c)): P and D cards skip the decimal-point test, so AOCTL6 must do it; a P or D continuation reaches APCRD2 only with ALOWWD = 0 (p.328 ll.9-12, as read); nothing landed turns ADCRDI off, so the page turns both ADCRDI and APCRDI off at APCRD4.
- **Two first-run findings, fixed in the deck:** a connective resets the counts (Ref. Manual p.76), so AOCTH1 cannot read the digit row from $LZC after it; and a continuation C card needs $2 reset to AOXW3.
- **Checks.** `tests/check_p329_reconstruction.py` (placement, landed words unchanged, the names; injections in its header). `gen_loader_deck_tb.py` mode `octal`: C cards with hex, a short card, a continuation, an ignored half word and an ignored card, two P cards (half and full word) and a D card, against absolute assembly, ALL TESTS PASSED, three measured injections in its header.
- **Open:** P/D continuations (need ALOWWD = 0); 12-0 and 12-7..12-9 in a hex column (only 12-0 is rejected); C28's "last half word not stepped" exception (a later loader); a 1 punch in a P card's origin point turns AOIGNI on but the patch is still inserted.

- **R0.4** The disk path for TWS and library reads (`AREADS`, p.327 ll.11-22) under the loader.
  - Oracle: the existing loader `bss` mode, extended to `SRNXAD` ≠ 0.

- **R0.5 How MCP reaches the chain.** Nothing above says how `TYPE,COMPILGO,FORTRAN` becomes fetched type areas.
  - Read L pp.266-274 (job control, the TYPE card; p.271 is already transcribed) for the chain table, the processor type-area names and the entry convention.
  - Add PROSA type areas for the LPC, the SMAC/FORTRAN processor, STRAP II and BSS (`prosa_dict.py` has none today).
  - Oracle: the listing's own name constants (e.g. `YFORTR (AX)DD(BU,48,6),FORTRAN` p.274, `ABSSID`).
  - **STATUS 2026-11-16: READ; names recorded; no area added.** The record is below.

#### R0.5, as read in the ink (2026-11-16)

**Where the listing is.** `docs/MCP_Mar63_250-445.pdf`. For printed pages 250-328 the PDF page is the printed page minus 249: p.266 is PDF 17 and p.274 is PDF 25. From p.330 on it is minus 250, because p.329 is missing from the scan: p.395 is PDF 145. Viewed as 150-200 dpi images this session:
- pp.267, 268, 270, 271, 272, 273, 274, 395 and 396 in full;
- p.266 ll.10-30, p.269 ll.9-54 and p.397 ll.1-23;
- for R1 and the names, p.291 ll.6-31, p.324 ll.10-29, p.326 ll.37-45, p.327 ll.1-28, p.332 ll.27-42 and p.334 ll.1-19.

Cited from the transcription only, and not re-read: p.103 (`SJCTWS`), p.384 (`YC4B5`) and p.386 (`WJC4G`). The transcriptions in `decks/mcp_bootstrap_p*.strap` were the finding aid.

**The plan's premise was wrong about where the chain is.**
- Pp.266-274 are JOB CONTROL PHASE 1 and UNCODE ("UNCODE SUBROUTINE TO DECIPHER SYSTEM CARDS", p.270 ll.24-25). They decode the TYPE card. They hold no chain table.
- The chain is in the `$EOJ` overlay (PUNID `22$EOJ`), at pp.395-397, under the banner "THE COMPILE AND GO SUB ROUTINES" (p.395 l.25).

**1. The TYPE card (pp.266-274).**
- UNCODE turns the card into 6-bit BCD: "CONVERT CARDS TO 6-BIYT BCD" (p.270 l.34, so printed), `BD,SCA6`.
- It breaks the card into 8-character fields at `YUCBF2`: "BREAK CARD INTO FIELDS" (p.270 l.39), `BD,SBRK8`.
- It hands the fields back: "TRANSMIT BROKEN OUT / CARD TO REQUESTED AREA" (p.273 ll.35-36).
- `YTOPGO` (p.271 l.23, "GO - SET COUNT FIELD TO PROPER / VALUE + GO TO NORMAL RETURN") compares field 2 with `YGOMK` "GO", `YCOMMK` "COMPILE", `YCNGMK` "COMPILGO" and `YUPDAT` (p.271 ll.25-32; the constants are p.273 l.44 and p.274 ll.6, 8, 12).
- For GO, `YBSSGO` (p.271 ll.43-50) makes the job a compile-and-go job with BSS as its processor: `L(BU,48),YUCBF2+2.` "-INTERPRET GO, AS CMPILGO,..." / `KF(BU,48),YFORTR` "-AND FORTRAN AS BSS" / `BZAE,YTOPCG` / `LF(BU,48),ABSSID` / `SF(BU,48),YUCBF2+2.`
- `YFORTR` is `(AX)DD(BU,48,6),FORTRAN X` (p.274 l.13). `ABSSID` is `(A*)DD(BU,48,6),BSS *` (p.291 l.8; that page was not re-read this session).
- `YC1TC BB,.41+Y1UCXW,YC1SCN` carries the remark "- BRANCH IF A COMPILE JOB" (p.266 l.26).

**2. The processor-control type area (p.395).**
- `YCOJB1` (p.395 ll.44-56) forms the name and fetches it: `L(BU,48),YUCBF2+2.0` / `LFI(BU,12),YCCIN,48` / `ST(BU,48),YDFCTA,12` / `B,DMCP` / `,DFETCH` / `YDFCTA DR(BU),(1)` / `,0` / `LVE, ,SJCTWS` / `,0` / `YCIODC ,0`.
- `YCCIN` is `(AX)DDI(BU,12,6),PCX`, its value printed `+00004763` (p.396 l.29).
- Reading the VFL offset from the accumulator's right end gives the name as **"PC" followed by the first six characters of the TYPE card's third field**:
  - field 3 sits in accumulator bits 80-127;
  - "PC" sits at 68-79;
  - the store takes the 48 bits that end 12 from the right, bits 68-115.
  - The offset reading is from the Reference Manual, printed p.56 (PDF 59), read in the ink: "The *offset field*, bits 44 through 50, specifies the number of bits by which the right end of the accumulator operand is offset from the right end of the accumulator."
  - `LFI` is a connective. At byte size 6 it would spread "PC" into two 8-bit bytes (p.75, as quoted in `bsv/StretchVFL.bsv`). Its printed second half-word, `414030.06` (p.395 l.48), has a byte-size field of 000, which means 8, so "PC" sits flat at bits 68-79. This was checked by assembling the line with strap_asm and comparing it with the printed binary.
  - **Run on the model** (`gen_loader_deck_tb.py pcname`): the three statements as printed give `PCFORTRA` and `PCBSS   `. Written with byte size 6 instead of the printed 8, both names come out wrong. The loader's own name-building (`LB` + 36 bits, p.327 ll.23-25) was also run, in R1's `bsslib` mode.
- **DERIVED:** a COMPILE or COMPILGO FORTRAN job fetches **`PCFORTRA`**. A GO,FORTRAN job fetches **`PCBSS   `** (the last three characters are strap_asm's blank fill of `ABSSID`; no listing prints A-mode bits).
- The fetched area goes into `SJCTWS`, "TWS FOR JC" (p.103 l.55).
- This 12-bit type + 36-bit area form agrees with `YMPFCH`, MCP's own overlay fetcher (p.269 ll.13-25, "SPECIAL PACKAGE TO PULL MCP PROGRAMS FROM THE DISK"): `(AX)DD(BU,12,6),22X` followed by a 36-bit area such as `$DUMP`, `SCOMD`, `$EOJ` (ll.45, 48, 54).

**3. The chain table: the PC area's content, in KSILO (p.396 ll.3-28).**
- The PC area's first card is the chain. `BD,SCA6` on 80 columns from `SJCTWS` carries the remark "-CONVERT COMPILER NAMES TO BCD." (ll.4-7).
- `B,SBRK8` from column 2 (`YUCBF1+.6`, `CF,71.`) into `YUCBF2`, with the field count kept in `YPCCT`: "-BREAK OUT CARD" (ll.8-13).
- Then:
  - `Z,KSILO` / `SC,$15,KSILO`: KSILO's count field is the number of compilers;
  - `LI(BU,18),4096.` / `-(BU,18),SSYRFT` / `ST(BU,18),KSILO+1.0` "-TELL COMPILERS HOW BIG TWS IS.";
  - `T,$15,YUCBF2,KSILO+2.0`: the compiler names, one per word, from **KSILO+2.0** on (ll.16-22).
- **So the chain table is KSILO+2.0 onward, one 48-bit type-area name per word, copied from the PC area's first card.** The listing does not print the card.
- The area may hold more cards than that one. P.396 ll.23-28 go on: `CM1111(BU,1),YCIDBT` "-SET READ SOURCE BIT" / `LV,$13,SJCTWS` / `V+I,$13,15.0` / `LC,$13,YCIODC` / `B,YC4B5`, which is p.384 l.24's "READ 1 CARD FROM SOURCE" (from the transcription, not re-read), with the source just past that card. What further cards the area holds is not printed.

**4. Stepping the chain and the entry convention (p.396 ll.30-56, p.397 ll.1-15).**
- `YC4INT` steps it:
  - `LV,$14,KSILO+.32` / `V+I,$14,1.0` / `KV,$14,KSILO` "-HAS LAST COMPILER RUN" / "-IS THIS THE LAST COMPILER" / `CM1111(BU,1),KSILO+.25` "-SET FLAG" / `SV,$14,KSILO+.32` "-UPDATE COMPILER POINTER" (ll.32-38);
  - then `L(BU,48),KSILO+1.0($14)` / `ST(BU,48),YDFCS` "-COMPILER TYPE AREA INTO SFETCH" / `LX,$13,YDKCRS` / `B,WJC4G` (ll.39-42).
- **Entry convention: each compiler is a binary deck stored as a type area, loaded by MCP's own loader.**
  - `YDFCS` (p.274 l.16) is the type area that resume load reads cards from: `TI,1,YDFCS,YRLDTA` then `B,DMCP / ,DFETCH / YRLDTA` (p.332 ll.8, 33-35), 15 words per card and 34 cards per arc (p.332 ll.27-30).
  - `WJC4G` (p.386 l.8) sets the loader limits and calls resume load (`,DRESLD`, p.386 l.25).
  - So a compiler is entered the way any binary deck is: by its branch card, through the loader's branch return.
  - This last step is my reading of pp.332 and 386, which I read in the deck, not re-read in the ink.
- After the last compiler, `YLASTC` (ll.47-56): `L(BU,48),YTWSTA-` "LOAD TYPE AREA FOR COMPILED P.P." / `ST(BU,48),YDFCS` / "COMPUTE NUMBER OF TWS ARCS LEFT." / "-SET READ SOURCE TO P.P." / `LF(BU,18),KSILO+2.` "-CHECK FOR BSS LOADER".
  - p.397 continues: `KFI,YBSSID` / `BZAE,YBB` / `LX,$14,KSILO+8.` "-TAKE P.+. LIMITS FROM KSILO" / ... `CM1111(BU,1),YTSP` "-SET UP FOR SPEC. BSS CASE" (ll.1-9).
  - `YBSSID (AX)DDI(BU,18,6),BSSX` prints `+00622222` (l.10). `YTWSTA (AX)DD(BU,48,6),))))))))X` (l.19).

**What this settles, and what it does not.**
- *Settled names:*
  - `PCFORTRA` and `PCBSS   ` (the PC areas);
  - `))))))))` (the compiled program on TWS; also the loader's `ATWSTA`, p.291 l.30);
  - the `LB` type of a library routine (`ALB`, p.291 l.29);
  - the 18-bit key `BSS`, with which KSILO+2.0 must begin for the BSS path.
  - These are now constants in `strap/prosa_dict.py` (`PC_TYPE`, `TWS_AREA`, `LIBRARY_TYPE`, `BSS_KEY`, `pc_area`), checked by `check_prosa_dict.py` against the two printed DDI values.
- ***Not settled, and not invented:***
  - the type-area names of the LPC, the SMAC/FORTRAN processor, STRAP II and the BSS processor;
  - the PC areas' card content, i.e. the chain itself.
  - For BSS, only the first three characters are fixed.
  - **So no type area for any of the four processors is added to `prosa_dict.py`.** An area needs its words, and the listing gives none.
- **A tension, recorded and not resolved.** C22-6729 p.7 prints the FORTRAN IV chain as "LPC, STRAP, LPC, BSS". If that were the PC card, KSILO+2.0 would begin with the LPC's name, and the loader's BSS test (p.324 ll.13-15, p.332 ll.4-5, p.396 l.56) would fail for a COMPILGO FORTRAN job. Either the LPC rewrites KSILO, or C22-6729's chain is not the PC card's, or that chain belongs to a later MCP. The March 1963 listing plainly supports one BSS case: GO,FORTRAN, whose PC area `PCBSS` must list a BSS-prefixed name first.
- **R0.6 STRAP II as a 7030 program (E6).** It is at step 3b (TABMAN) per `docs/strap2_7030.md`. Every "under MCP" step from R2b onward that assembles anything needs it, and R5f needs it outright. Until then the host STRAP II (`strap/strap2/`) is scaffolding.

### R1. Close the loader's remaining paths with driver-built tables (small; test only)

- Add a second subprogram to `gen_loader_deck_tb.py bss`, then a library entry: `LB`+name type area, spec G7, CHOSEN form.
- Then C, P and D cards (after R0.3).
- Oracle: absolute-assembly equality, the pattern the suite already uses.
- Inject: a wrong `SRNXAD` chain, a wrong named-common index width.
- Size: about 1 day of testbench work; no new 7030 code.
- **STATUS 2026-11-16: the second subprogram and the library entry ran. C, P and D were NOT built (R0.3).** Details and injections are in `tests/gen_loader_deck_tb.py`'s header.
  - **`bss2`, 29 checks.** Table 1's `SRNXAD` points at a second table, so `ARNRM2`-`ARNRM5` (p.327 ll.1-22) run with a next table. The second subprogram (four named commons, so `i` is 3 bits; BL2 shared, at index 1 where the first has it at 2; a two-word vector) then loads equal to its absolute assembly and ends the job through `ARNRM4`.
    - `YRLDTA` holds `))))))))`.
    - `$13` holds `AREADS` (p.331 l.40) with its value increased by the disk address (CHOSEN 557, arc 1 word 45) and its count reduced by (557 mod 512) // 15 = 3. That is p.327 ll.12-19 as read, now run.
    - Injections: a wrong `SRNXAD` failed 17 checks and ran out the step cap (the whole second subprogram, the chain end and `$13`). A wrong `i` width (punch.py) failed exactly the second subprogram's 6 instruction words.
  - **`bsslib`, 29 checks plus the end return's.** Table 2's bit 63 is 1. `YRLDTA` holds `LB` and the planted 36 bits (CHOSEN `SINE  `; spec G7), and `$13` holds `AREAD1`.
  - **How a library routine ends.** Its card count is set to 0 (p.324 l.28) and is decremented before it is tested (p.326 ll.41-44), so no card ends it. A first run measured the count wrapping and the vector left untransmitted. The end comes from resume load.
    - DFETCH's second return is `B,YLERR` (p.332 ll.40-41).
    - `YLERR` handles the "CASE WHERE BRANCH CARD IS MISSING" (p.334 ll.2-3). On a BSS job with a library table it goes to `YAERR1`, "-FETCH END RETURN ON A BSS JOB": `LI(BU,18),1.` "-LIBRARY ROUTINE WAS READ" / `ST(BU,18),ARCDCT` / `B,ARNORM` (p.334 ll.12-16, read in the ink).
    - The driver plays that end return. It is CHOSEN that the LB area's end gives it; DFETCH's end-of-area behaviour was not re-read.
    - ARNRM1 then counts 1 to 0. Both vector words are sent and the job ends through the branch return.
    - Injection: p.334 l.14 as `LI(BU,18),2.` fails exactly the two vector words, the branch address and the PC.
  - Control: a card count planted in a library table changes nothing (p.324 l.24).
  - **C, P, D: run through the reconstructed p.329** (R0.3 below, mode `octal`).

### R2. RECONSTRUCT the BSS processor as a 7030 program (medium; about 2-4K words, a guess; basis: 9F07's BSS Control of about 870 FAP lines plus Library Search of about 1,200, scaled up for the 7030's segmentation phases and three tables)

**Sources.** C28-6379 pp.7-14, 22-23 (all of it); C22-6728-1 pp.88-94; C22-6751 App. A/D. Analogue: 9F07 and R23-9673 for scan and library-search mechanics.

**Order.**
1. **R2a**, single segment: the scan (spec §6.3), the three tables (Figs. 1-3), matching and library fetch, allocation (spec §6.5), the relocation table (Fig. 4), the storage map, KSILO words 8-11, and messages.
   - Oracle: **C28 p.17 Example 4's map**. Every origin, size and common address is given in octal, and the arithmetic is already checked in the spec.
   - Build Example 4's subprograms as STRAP-punched stubs of the printed sizes, run BSS, and compare the map line for line.
   - Inject: drop the "largest common wins" merge and watch the common origins move.
   - **STATUS 2026-11-17: BUILT, single segment, staged; the map reproduces p.17.** The record follows.
2. **R2b**, under MCP: `B TYPE,GO,FORTRAN` invoking BSS through the p.271 rewrite, with output on the printer.
   - **STATUS 2026-11-17: the table half RUN.** BSS's relocation table and KSILO 8-11, as the deck leaves them, are read by MCP's own resume load and loader, which load Example 4 as p.17 lays it out; C10 and C11 settled. The record follows R2a's. Still open: BSS reached through `B TYPE,GO,FORTRAN` and p.271, and the map on MCP's printer.
   - Oracle: C22-6751 p.30's Example 4 deck shape and C28 p.22 messages.
3. **R2c**, segmentation and the link program.
   - Sources: C28 pp.10-14 phases 1-8 and Figs. 5, 6, 8.
   - Analogue: C28-6331 IBLDR overlay, for the link program's encoding (spec G8-G10), labelled.
   - Oracle: C28 Fig. 6 and Fig. 8's printed legal and illegal transfers, plus the segmented-job error messages.
   - Size: comparable to R2a.

**Labels.** Every guess is CHOSEN, citing spec G-numbers. The header is RECONSTRUCTION.

#### R2a, the record (2026-11-17)

**Pages read in the ink** (C28-6379-0, PDF = printed): pp.7, 8, 9, 10, 12, 13, 15, 16, 17 (at 400 dpi for the map), 18, 19, 22, 23. Pp.18-19 (Appendix A) label card columns and print some field widths; the bit offsets within a column in the deck are derived from those widths, and are CHOSEN where a page does not draw them. The loader lines the deck cites (L pp.171, 324-327, 331, 333) come from the transcriptions in `decks/` and were not re-read for R2a.

**The oracle, transcribed** from p.17 into `tests/check_bss_example4.py` (`MAP_SUB`, `MAP_COM`): ten subprogram rows and five common rows. The spec's octal sums (§6.5) agree with it.

**Built:** `decks/bss_7030.strap`, labelled RECONSTRUCTION, 759 words of code at 200000-201366 (octal). It does the following:
- scans the subprogram decks: the program card with its continuations, common definition cards, the first instruction card's index word, the vector's data cards, and size from instruction and base-0 data cards;
- ignores T, super T, B, absolute, C, P and D cards (p.9 items 7, 10, 11);
- builds the three tables of Figs. 1-3;
- matches names and fetches from the library, repeating until every third-table entry is linked;
- allocates storage: subprograms from 33.0, the library above them in fetch order, blank common at the top, named commons below it in second-table order;
- merges duplicate commons, the largest winning (p.8 item 2, p.9 step 4, p.12 Phases 2-3), and checks for overlap;
- builds the relocation table in the loader's layout, with the library entries in disk order;
- sets KSILO words 8-11;
- prints the storage map;
- prints messages, RUN on the model: 2; 3 (T.V. INCOMPLETE, ILLEGAL TYPE OF CARD, INCORRECT CARD ORDER, RELOCATION TABLES ARE TOO LARGE, and the console line); and 10;
- has code WRITTEN but NOT RUN for: TOO MANY NAMED COMMONS, TOO MANY TRANSFER VECTORS, continuation program cards (C1; p.18's blank-columns-6-8 mark is not tested), and the ERRC 20/21/22 halts.

Every convention is CITED or CHOSEN in the header (C1-C15). The deck's I/O is labelled SCAFFOLD: a TWS core image in the loader's arc geometry, a library directory standing in for the `LB` areas, and a print buffer.

**The comparison, row by row.** On the model, every row matched at the first run, and the control passes 35 checks in 305,759 steps.

| row | printed and got |
|---|---|
| `*MAIN*` | 000041 000010.0 000745 NO |
| `STEP` | 001006 000022.0 000441 NO |
| `RANDM` | 001447 000000.0 000007 NO (its card says all 1's, so the 7 is the scan's) |
| `POLY` | 001456 000022.0 000346 NO |
| `DERIV` | 002024 000022.0 000271 NO |
| `VALUE` | 002315 000022.0 000134 NO |
| `FISIP*` | 002451 000001.0 000007 YES |
| `IOCS*` | 002460 000002.0 003037 YES |
| `SPTXT*` | 002460 001124.0 E. P. YES |
| `UST*` | 005517 000001.0 000002 YES |
| blank | 213713 000014 (the origin is by construction: the test plants U = 213766 for T = 43 words, rule C7) |
| `DIFF` | 213703 000010 |
| `A` | 213535 000146 |
| `STE` | 213527 000006 |
| `POL` | 213363 000144 |

Two halves of the test check different things:
- The calls, the common declarations and the library's disk order are CHOSEN by the test so that the rows discriminate.
- The relocation table (43 words) and KSILO 8-11 are compared with the test's own reckoning of rules C3-C14. KSILO 9-11 are planted with a 0xAA sentinel, so a field the deck never writes shows; ERRC starts at 255 in the byte the test reads. That half tests the deck against its own rules, not against a page.

**Injections**, measured and restored by copy and cmp. Observed sets are in the test's header.
- **Largest-wins dropped for named commons:** A becomes 213603 000100, STE 213575 and POL 213431, plus 5 table words.
- **Largest-wins dropped for blank common:** blank's amount reads 000000.
- **The data card's secondary count dropped from the extent:** RANDM's size reads 000002, and rows 4-10 and 17 table words move.
- **The library sorted by fetch order, not disk order:** 4 table words fail.
- **KSILO+11.0 never written:** KSILO+11 fails (the sentinel survives).

**Not built.** Each item fails loudly or is listed:
- the O card (ERRC 20);
- a data or block-data subprogram (ERRC 22);
- message 1's sequence and check-sum checks;
- DEFINE and DEFI with messages 8-9;
- K, A and Z cards;
- the storage taken by B IOD and REEL cards;
- messages 4-7;
- the print and console through MCP.

**Not yet run (at R2a):** BSS's table fed to MCP's loader. That is R2b, which must also settle:
- the 36-bit library name (rule C10, spec C8/G7);
- whether the card count should include the FORTRAN branch card (rule C11).

Both are settled, and the table is fed, in R2b's record below.

#### R2b, the record (2026-11-17): BSS's table read by MCP's loader

**Pages read in the ink for R2b** (PDF page in brackets):
- MCP listing, printed p.291 [PDF 42] ll.8, 27-30 (ABSSID, ARCDCT, ALB `(A*)DD(BU,12,6),LB`, ATWSTA `(A*)DD(BU,48,6),))))))))`); p.324 [75] ll.12-29 (AFPCRD); p.326 [77] ll.36-47 (ARNORM, ARNRM1, ARNRM2); p.327 [78] ll.1-30 (ARNRM2-5, ARNRM3's `LF(BU,36,6),0($1)` printed `044600.06 70`); p.331 [81] ll.24-40 (ATBL, AREAD1 `XW,-15.,0,,7`, AREADS `XW,-13.,35,,7`); p.332 [82] ll.1-56 (resume load, the read loop, the `$FETCH` call, YLOAD/YLOADA/YRLLL/YLJSLT/YLBRA/YBCENC); p.334 [84] ll.1-16 and 51 (YSUKFX, YLERR, YAERR1/2, YSUKM's text).
- C28-6379-0 pp.7, 9, 10 (PDF = printed): card order, item 9, the table's contents (7)/(8), Fig. 4 and its notes.
- C22-6728 (6728-0) p.82 (PDF = printed): Fig. 39 and its legend.
- From transcriptions only, NOT re-read (each cited as such where used): p.333 ll.1-28 (YARSL; the deck's `!CHECK` lines agree with the print), p.384 ll.19-20 and p.396 l.47 (who sets KSILO+1.19 and SCORG), p.250 l.45 (who sets REJJOB.60), p.108 l.5 (DMCP = 32.0).

**C10, the library name: SETTLED, 36 bits of A6.** The loader reads `LF(BU,36,6),0($1)` (p.327 l.24, binary `044600.06 70`: 36 bits at byte size 6) behind `LF(BU,12,6),ALB,48` and stores `SF(BU,48,6),YRLDTA`, the type-area name `$FETCH` is given (p.332 l.35). 6728-0 p.82 Fig. 39 draws the library word 0 as SRDKAD bits 0-35 with an empty box to 62 and SRLIB at 63, and its legend says `SRDKAD SYN(BU, 36, 6), 0.0` "a 36-bit field containing a type-area name for a library subprogram". ALB and ATWSTA (p.291 ll.29-30) are `(A*)DD(BU,n,6)`: type-area names are six-bit characters. So word 0 bits 0-35 are six A6 characters, and that is CITED. C28 p.10's note, "The first 48 bits of the first word contain the entry point name", is not what this loader reads; bits 36-47 are never read (p.324 l.24 sends a library entry's count to 0 before it is used), so nothing there is testable, and the deck does not widen its field to meet the note (recorded, spec C8). RECONSTRUCTION: which name goes in (the subprogram's first entry point, C9) and that the library's type area for it is "LB" + that name, six characters blank-padded (spec G7: no page names the LB areas). The deck's rule C10 (A8 to A6 by dropping each character's two high bits) is exact for the 48-character set, whose codes are all below 64 (strap/charsets.py, Reference Manual p.166).

**C11, the card count: SETTLED, the FORTRAN branch card is not counted.** C28 p.7: "Input to the BSS processor consists of a collection of subprograms, each of which begins with a FORTRAN program card", the card order A-G "within each subprogram" has no branch card, and "The last subprogram must be followed by a FORTRAN branch card"; p.9 item 9: it "is used to signal end-of-deck to the BSS processor"; Fig. 4 (p.10) "Number of Cards in Subprogram", Fig. 39 "Count of cards in subprogram". The branch card belongs to the deck, not to a subprogram. MEASURED LIMIT: the loader cannot tell. A FORTRAN branch card it reads goes AFPCRD -> ARNRM1 and is counted like any card (p.324 l.12, 6728-0 p.81), so with the last entry's count one HIGH (it then takes the branch card) the job still loads exactly; only the number of cards `$FETCH` served shows it (below). R1's mode `bss` driver counted the branch card; that was its CHOSEN table, for a deck with no BSS, and this record supersedes it for BSS's.

**Built and run:** `tests/check_bss_mcp_load.py`.
- **Run 1, BSS:** check_bss_example4's machinery, on Example 4's subprograms rebuilt as stubs of p.17's sizes that also reference every common they declare and blank common, put a data word in each named common, and carry 160 data words in *MAIN*, so the 53 input cards cross a 34-card arc (POLY straddles it; DERIV and VALUE start in arc 1). BSS still prints p.17's map row for row.
- **Run 2, MCP:** the LOADER image (pp.99-334), with BSS's table words and KSILO 8-11 copied in exactly as run 1 left them. Planted as MCP leaves them for a GO job: KSILO+2 = BSS (p.271), KSILO+1.19 = 1 (p.384 ll.19-20 put the TYPE card's bits there; which TYPE sets it is not established), SICBU a sentinel; the image already holds SCORG = 0 (p.396 l.47 "SET TOGO (ZERO)") and REJJOB.60 = 0 (p.332 l.54 BBZ: a 1 is "JOB CANNOT BE RUN BECAUSE OF INPUT DIFFICULTIES"). SCAFFOLD: TWS and the LB areas as core images, and `$FETCH` as a stub at word 32 (DMCP). The stub tells the `$FETCH` call from `$RET` by SICBU, which only p.333 l.2 writes; it serves 15 words from word YDFRDA of the area YRLDTA names, or the end return past an LB area's end. No IBM word is changed. Entry at YRESL1 (p.332 l.2); from there IBM's code runs: YARSL, ARNRM5, the read loop, ALOADR, YLERR/YAERR1 for each library routine, ARNRM4, YBCENC, p.333 ll.1-5.
- **Oracle:** each subprogram assembled ABSOLUTE at p.17's printed origin with its commons at p.17's printed common origins; each vector B,entry;NOP with p.17's entry; SICBU = *MAIN*'s entry 000051.0; the loader's error word YLJSLT unchanged; `$FETCH` served exactly the subprogram cards (53 TWS + 12 LB), never the branch card.
- **Result:** run 2, 214 bench checks pass (212 checks, the PC at DONE, the cycle bound), 341,736 cycles; the library order the loader read was UST*, IOCS*, FISIP* (disk order), and IOCS*'s second entry SPTXT* reached VALUE's vector. Run 3/4, no library calls (so VALUE, on TWS and followed by the branch card, is the last entry): 202 pass (200 checks), 280,355 cycles.

**The sign bit, checked.** LV takes a half word's bit 24 as the index value's sign (the model, `StretchExecute.bsv` dixop_LV; the stub's first bug was LV on YDFRDA, whose `,0` prints `000000.00 80`). BSS writes only the 24-bit fields of KSILO+9 and +10 (deck rule C12), so their bits 24-31 are as MCP left them. That is harmless on this path, as read: YARSL takes KSILO+9.32 with LR (p.333 l.26), a refill without sign, and ARNRM5 writes it back with SV (p.327 l.10) before AFPCRD's LV (p.324 l.17) reads it; ARNRM4's LV of KSILO+10 (p.327 l.28) passes only the address on by SVA. MEASURED: a variant deck clearing those bits whole and the committed deck both load correctly, 341,736 cycles each; the deck is unchanged. (YARSL's LR, p.333 l.26, is from the transcription, not re-read in the ink.)

**Measured** (observed sets in the test's header; the deck injections rerun on the committed deck, same sets):
- C11, count one HIGH on the last entry (no-library run): only `fetches_53_no_branch_card` fails (54 served), 282,079 cycles; every loaded word passes. Count one LOW: only `loaded_213542` fails (VALUE's last card, its word in A, not loaded).
- The disk address one card late (deck, after SCPR1L, `+I(BU,18),15`): 4 fail: `loaded_1006` (STEP's first word), `loaded_1447` and `loaded_1455` (RANDM's), and the fetch count (67 served, not 65); 348,818 cycles.
- The library name left in A8 bits (deck, RT3 `ST(BU,36)` for `SF(BU,36,6)`): 11 fail: YRLDTA names no LB area, so `$FETCH` stops at NOAREA (the PC check), 53 cards are served (the TWS ones only), SICBU keeps its sentinel, and eight words of FISIP*, IOCS* and UST* (2451-2462, 3604, 5517-5520) stay unloaded.
- The common origins one half word late in the table (deck, RT5 `V+I,$13,3.0` for `2.32`): the step cap is reached and 52 fail, read mid-run (so not a clean set): words of every subprogram, its vector and its common references among them.

#### R2b, the job half (2026-11-17): GO,FORTRAN to BSS's map, under MCP

**Pages read in the ink** (printed / PDF): MCP listing p.250/1 (l.45 RTONRJ `BZB1,REJJOB.60,RSAM`, binary `230364.74 80 230120.34 0C`; ll.29-33 MCP's own `$SPR`), p.271/22 ll.1-50 (YBSSGO ll.43-50 as transcribed), p.384/134, p.386/136, p.274/25 (ll.44-46: YEOJS is set for `$ABEOJ` only), p.333/83 (ll.1-5; l.26 `LR,$2,KSILO+9.32`, which the table half had from the transcription), p.395/145 (ll.44-56), p.396/146, p.397/147 (l.17 YDKCRS: count 0); MCP_Mar63_001-249 p.108/115 l.5 (`D MCP SYN,32.0` = 000040.00+) and p.201/208 (SCSPRT -> CSTART); C22-6678-1 p.7 (definition card: B in column 1, name 2-9, statement 10-72) and p.20 (`$SPR`); C22-6728-1 pp.65 and 86 (JC4's compiler control; resume load). This closes the three transcription-only lines of the table half's record (p.250 l.45, p.271 ll.43-50, p.108 l.5): all match.

**Built and run:** `tests/check_bss_mcp_go.py`, IBM's words unchanged.
- **Stage 1:** the TYPE card read by `$SCR` (stub), then UNCODE, YTOPGO, YBSSGO (p.271 l.45's rewrite FORTRAN -> BSS), YTOPCG (01011), p.384 ll.19-22, YCOJB1 (`$FETCH` PCBSS, stub) and p.396 ll.1-28 lay the chain into KSILO, stopping at YC4B5. 61,347 cycles. **Settled: KSILO+1.19 = 1 is set by a COMPILGO-class TYPE, YTOPCG's 01011, which GO,FORTRAN becomes** (the table half planted it). Controls: `TYPE,GO` gives 00100, SCORG 0, KSILO untouched; `TYPE,COMPILGO,FORTRAN` asks for PCFORTRA.
- **The separator, measured:** MCP's SCA6/SBRK8 break on the 0-3-8 punch, not Appendix F's 4-8 comma; with the comma UNCODE's compare fails (p.270 l.49) and the job goes to YTCERR and the spool print.
- **Stage 2, PLANTED:** YC4B5 to WJC4G1 (the PC area's LIM and IOD cards, DECODE, Assign, Move) is not run: those cards are printed nowhere we hold, and Assign/Move need JC1's PP tables. SLRBU is planted as YL1 leaves it for a CHOSEN `LIM,200000,214777` (since 2026-11-18, later: `LIM,200000,214513`, below IPL's SBAMCP = 214514, the base of MCP's I/O location table, C22-6728-1 p.274).
- **Stage 3:** from YC4INT (p.396 l.30): YDFCS <- BSS, $13 <- YDKCRS, WJC4G (p.386) primes `$RESLD` and gives `$RET`; the stub stands in for the dispatcher and enters YRESL1; resume load clears PP memory from 41 for SBAPP's count and reads the absolute BSS deck (137 cards then, 140 since the `$SPR`/`$EOJ` code) (punched by the host STRAP II) from type area BSS with `$FETCH` (stub over a core image), ALOADR loads it, and p.333 returns SICBU = 200000, where the stub enters it. YEOJS stays 0 (C22-6728-1 p.65: YEOJS = 1 is an abnormal EOJ; MEASURED, planted 1 the chain is rejected). YRLTT+2.50 is planted 0: it marks the 74.32 entry that "forces resume load to use $SCR" (C22-6728-1 p.86, read in the ink 2026-11-18). RECONSTRUCTION, the dispatcher's setting; MEASURED, left as unwritten memory the loader reads `$SCR`. The type area is contiguous: YDKCRS's count is 0, so the end-of-arc step never fires.
- **Stage 4:** BSS runs to its halt with ERRC 0; all p.17 map rows, the 43-word table and KSILO 8-11 match check_bss_example4. Stages 3-4, 1,459,437 cycles then (stages 3-5 now 1,530,530; the record below).
- **Measured injections:** ABSSID spelled BSX fails exactly the eight 1a checks; type-area cards 41 and 42 swapped stop the loader at the 41st card (sequence error) and fail 27 checks (all of stage 4, and five of stage 3).

**Open (what blocks the rest):**
1. **The printer path: RUN 2026-11-18, record below.** Open past it: the record's write (`$W`, p.202-204) and the output EOJ (CEOJ), then the 1401 side.
2. **Stage 2,** above: the LIM and IOD cards of the PC area, and JC1's PP tables for Assign/Move.
3. **MCP's dispatcher** (the unprime through YRLTT) and `$RET` into a loaded program are stubs. For `$EOJ` (2026-11-18) YMPFCH is IBM's code; only DFETCH, its disk fetch, is a stub. Since 2026-11-18 (later) resume load's own fetch of 22LOADER also runs through IBM's YRESLD and YMPFCH (p.291 ll.50-51, p.269), with DFETCH the stub.
4. **The chain's end:** BSS leaves by `$EOJ`, and MCP's YC4NO, YMPFCH, p.381, YC4INT, YLASTC, p.397, TJUNAS, YL1, YIODSO, YRDFSO and YPPID4 take it to the `$FETCH` of the compiled program `))))))))` (RUN 2026-11-18, bypass mode as IPL leaves it; record below). **Since 2026-11-18 (later) the GO phase runs to the compiled program's entry, on the post-IPL core image** (record "the GO phase from the post-IPL image" below): the fetch is served from a TWS core image (SCAFFOLD), job control finds no IOD card and primes resume load, and resume load as the BSS postprocessor loads the program and gives `$RET` with SICBU = `*MAIN*`'s entry. Not run: the program itself, and TASIGN (no IOD cards on this path).

#### R2b, the printer path and `$EOJ` (2026-11-18): the map through `$SPR`

**Pages read in the ink** (printed / PDF): C22-6678-1 p.20/20 (the `$SPR` line: 17 full words, 136 eight-bit bytes; byte 0 carriage control, Restore 00000001 `1`, Single 00100000 `-`, Double 00100001 `J`, Triple 00100010 `K`, Quadruple 00100011 `L`; "The 132 bytes which follow, must be 8-bit BCD (A8)"; 3 padding bytes; `B,$MCP / ,$SPR / ,FWA.(I) / ,N.(I)`) and p.22/22 (`$EOJ`: `B,$MCP / ,$EOJ`, "under no circumstances will control be returned"). MCP_Mar63_001-249 p.117/124 (ll.1-48, SIFAE, SIFAD, MIF6), p.118/125 (ll.1-50), p.201/208 (ll.1-11, SCSPRT), p.203/210 (ll.1-56), p.209/216 (ll.42-55, CNUM SYN,12.), p.210/217 (ll.1-28 and 39-54, "X=(133*6*CNUM+5)/64", ASERR), p.201/208 ll.44-56 (ARET), p.121/128 ll.1-13 (MIFTTT), p.111/118 ll.1-8, p.116/123 ll.12-31, p.33/40 ll.49-53 (IPL's $IA and XBOUND); MCP_Mar63_250-445 p.274/25 (ll.21-52). C22-6728-1 PDF 170 and 174 (OCR, checked against the listing): the output tape's printer record "contains twelve full lines"; the print program "begins at CSTART", operates enabled, checks PP parameters with ACHK, exits with `$RET`.

**Built:** `decks/bss_7030.strap` gains SPRSW (assembled 0, so `check_bss_example4` is unchanged and passes as before). With SPRSW = 1, PRINT goes to PRSPR: SPRL (17 words of A8 blanks) gets byte 0 = single space and LINE in bytes 1-120, then `B,$MCP / ,$SPR / ,SPRL / ,1.`; the normal end stores ERRC 0 and calls `B,$MCP / ,$EOJ`. CHOSEN: single space on every line (MCP's own `$SPR` line ASERR, p.210 l.50, starts with `-`), one line a call; the message ends (ERRC 2, 3, 10) still halt. The call's half words assemble to p.203 ll.13, 15's printed `000103.40 80` and `000001.00 80`.

**Run** (`tests/check_bss_mcp_go.py` stages 4-5): the stub enters BSS enabled, with SL = 0, the interruption address at its own table, IPL's bounds (only 32.0 protected, p.33 ll.51-52) and MCP's mask. Each `B,$MCP` traps IF; STUBIF (SCAFFOLD for SIFAE's PP half) saves the low registers as p.117 ll.5-6 do and enters MIF6+.32. IBM's code then fills SCSPRT and enters CSTART enabled; ACHK checks the parameters against SLRBU's limits; CTRANS converts each line to 133 six-bit characters in buffer X. After 12 lines (CNUM) CBTA = 1, CWA is refilled to buffer Y and no `$W` is issued. Every p.17 row decodes from buffer X. ARET's `$RET` traps again, and IRET (SCAFFOLD for the return routine) restores the PP and returns to the normal return SCSPRT+1.32 holds. `$EOJ` goes through the same path to YJC4TT and YC4NO, which with no PP I/O and not `$ABEOJ` reaches YC4B3. 1,530,530 cycles for stages 3-5.

**The character code.** The print program keeps six bits of each A8 byte (p.203 l.39 `SF(BU,48,6)` of `LF(BU,64,8)`). p.20's five control characters match `strap2/a8.py`'s A8 exactly, and every 48-set code is below 0o100, so the six bits are the A8 code itself: the BCD B-A-8-4-2-1 bits (`-` = 100000, `J` = 100001). How the 1401's peripheral output program prints them is not read (not landed).

**Measured injections on the YC4B3 bench, 2026-11-18** (superseded by the stage-6 re-measurement in the test header: fwa 40, nobd 48, abeoj 14, order 54; the others unchanged): control byte omitted, 18 fail; FWA outside the PP limits, ACHK -> ACHERR, 30 fail; p.203 l.36 16 -> 15, 19 fail; l.39 byte size 6 -> 8, 20 fail; `$ABEOJ` for `$EOJ`, 4 fail (YEOJS = 1 and a `$DUMP` the stub does not serve). ENTER's BD a NOP, 38 fail (BSS never entered; the cause not isolated). The earlier ABSSID and card-order injections were re-run: 8 and 44. Stage 5 also asserts YLLSAV.25 = 0 and SMAXRN's count 0 (p.274 ll.26, 29-30), so the stop at YC4B3 is not the I/O-wait path's.

**SCAFFOLD, and what blocks the rest:**
- **SIFAE's PP half** (p.117 ll.20-28) is not run. Its l.28 copies STLR into SLRBU, which would replace the PP limits that ACHK reads with this bench's register 3. Running it needs the PP to run under its own limits (bound control bit 1, outside protected). But BSS writes KSILO+8..11 in MCP's area, and a DS there is always masked. How MCP let a processor write KSILO is not read.
- **The return routine** for a major package's `$RET` (KFRONT and the service-op return; MPP1's `Z,MCR`, p.142 from the transcription, among it) is a stub: IRET restores the PP's registers and SL but leaves MCR as p.117 l.47 set it. It is the same blocker as item 3 above.
- **The record's write.** The 12-line record in buffer X is written by `$W` only at the next `$SPR` (CAOS3A, p.203 l.54 - p.204 l.12) or at the output EOJ (SAEOJT -> AEOJ, CEOJ p.204 ll.14-39, then `$WEF`). The `$W` path was not run or examined beyond the transcriptions (it names the output tapes CT11/CT21 through AMR). Running the paper side needs the 1401 peripheral output program, which is not landed.
- **`$EOJ` past YC4B3: RUN 2026-11-18 to TASIGN (overlap), then in bypass mode to YPPID4's `$FETCH`; records next.**

#### R2b, `$EOJ` past YC4B3 (2026-11-18): back to job control, to TASIGN

**Pages read in the ink** (printed / PDF, MCP_Mar63_250-445): p.269/20 (ll.13-56: YMPFCH, YFDO's `B,DMCP / ,DFETCH`, the name, RELFWA, FWA, N, M, returns; YXWEJM `XW,YEOJTA,YPPMEM` 231170.00+ 020000; YEOJTA's `BE,YPPMEM` and `$EOJ`), p.381/131 (ll.11-37), p.397/147 (ll.1-19), p.388/138 (ll.27-32), p.434/184 (ll.6-12), p.410/160 (ll.47-53, the `BD,$` error stops T H .. T P). Also C22-6728 p.197/197, the communication region: 7.0-7.17 "Number of arcs occupied by compiled program", 7.25 "Reject flag". The `$FETCH` calling sequence is C22-6678-1 p.21 (docs/mcp_macros.md). Pages passed through from their transcriptions only: p.396 ll.30-56 (read for batch 30), pp.398, 406-408, 436-437.

**Run** (`tests/check_bss_mcp_go.py` stage 6). YC4B3's `B,YMPFCH` reaches YFDO, and its `B,DMCP` traps IF. STUBIF serves `$FETCH` (DFETCH SYN,66.32, p.105 l.36) as SCAFFOLD:
- it checks the name `22$EOJ` and FWA = YPPMEM;
- it copies the type area, a core image of pp.381-439 planted at 260000 (unwritten words 0, CHOSEN);
- it sets M = 1692, restores registers 8-31 and returns enabled to the normal return.

IBM's code then runs:
- YMPFCH stores `$EOJ` in YMPSAV, sets YFHBR to 020000 and enters it.
- p.381 l.11 sees $14 = 65.0, not SJC4. ll.13-14 restore SIT+20..47 from FWIT (checked against a sentinel). l.17 sees SCORG = 1 and goes to YC4INT.
- At YC4INT the pointer, 1 + 1, is above the count 1, so YLASTC runs: SCORG = 0, KSILO+7.25 = 0 (not rejected), KSILO+1.19 = 1, and YDFCS = `))))))))`.
- p.397 sees KSILO+2 = BSS and SYSMOD = 00 (overlap): $14 = KSILO+8, $13 = YPPBSD, $15 = WJ4PFF and YTSP set. It goes to TJUNAS.
- TJUNAS finds TMAXRF's count 0 ("IF NO IODS FOR LAST JOB"). TJEND finds SPROGS 0 and goes to YC4BZ, which returns to WJ4PFF.
- SCNFCG is 1 as assembled. So BZBZ clears it, `CM1111(BU,1),WJCW` marks a configuration change, and the run reaches TASIGN with $15 = WJCW, where the bench stops.

1,677,355 cycles for stages 3-6.

**What blocks TASIGN (MEASURED):** with the configuration-change flag set, TA9 (p.406 l.35) walks the channel status table at SXCHAN. IPL builds that table. In the image SXCHAN is p.103 l.28's assembled `XW,0`; it was not read at the halt. Observed in the PC trace with the stop removed: TA9's loops, then TA9F and MCP's own T N `BD,$` (021725.00, p.410 l.52, "MACH CONF CH. ASSIGN BIT ON - MULTI"). Inferred, not observed: the scan walked a table based at 0, so the halt is an artifact of the missing table. With no configuration change, TASIGN would instead walk JC1's PP reference table (TSAV), which is not built either (stage 2's blocker).

**Deciding bits left as the image assembles them (SCAFFOLD):** SCNFCG = 1, SYSMOD = 00 (overlap), TMAXRF = 0 and SPROGS = 0 (no I/O and no queued interrupts for this job, consistent with no IOD cards), and KSILO+7 = 0. p.395 l.46 zeroes KSILO+7, and the reconstructed BSS does not set the arcs of the compiled program (C22-6728 p.197). That is an open item of R2a, since C22-6728 p.197 says "At the end of the chain, MCP expects to find in the communication region the number of arcs occupied by the compiled program."

**Measured injections:** see the test header.

#### R2b, the GO phase in bypass mode (2026-11-18, later): past p.397 to YPPID4's `$FETCH`

**SYSMOD is taken from a real IPL.** A whole-core dump of `StretchMcpStartTb` (IPL from tape with p.1's IOD deck, the CLOCK and BYPASS commands IPL primes, JC4 polling at ZJOBC1) reads SCOMRG (215001) as `2c86000000000000`: SCNFCG 1, SL 1, SM 1, SYSMOD 10, SPPBT1 1, SPPBT2 1. The image assembles `a800000000000000` (SYSMOD 00, overlap). p.376 (PDF 126, in the ink) l.37 ZBA1X `CM0000(BU,1),SYSMOD+.1` "SET BYPASS FROM IPL MODE" and l.38 `CM1111(BU,2),SPPBT1` "SET SWITCHES FOR BYPASS FIRST". `gen_mcp_boot_tb.py` now pins that SCOMRG word at the start bench's stop. `check_bss_mcp_go.py` plants SYSMOD = 10 from it (`POST_IPL_SYSMOD`), in stage 1 and stages 3-6 alike. The other SCOMRG bits are left as the bench has them. The injection: ZBA1X's `CM0000` replaced by NOPs on the disk copy of 22SCOMD. Only the pin fails, reading SYSMOD 11, IPL mode. SCNFCG (1), TMAXRF's count (0) and SPROGS (0) are the same in the dump as in the image. So the earlier SCAFFOLD label on them is lifted, for JC4's idle state before any job. SYSMOD was the one deciding bit that differed.

**Run.** p.397 (PDF 147, in the ink) l.6 `BB,SYSMOD,TJUNAS` "-IF BYPASS" is taken with $15 = YL1 (l.5), $14 = KSILO+8 (l.3), $13 = YPPBSD (l.4). Then:
- TJUNAS -> TJEND -> YC4BZ return to YL1 (p.384 ll.36-49): YEDLL and SLRBU from KSILO+8, SCORG 0, and SYSMOD.0 = 1, so not `WJCV-1.0` (l.49) but ll.50-54, YIODSO.
- YRDFSO (p.387, PDF 137, in the ink, "SWITCHING SUBROUTINE TO READ ONE CARD FROM SOURCE"): $13's flag is on, so YICDTM; SCORG 0, so YPPID4.
- YPPID4 (ll.22-38): YI4TA <- `))))))))`; YPPBSD's value -13. + 15. = 2.0 is RELFWA, the first card past the arc's two header words; N = 15 to YBCBU; `B,DMCP / ,DFETCH`.
- The IF trap reaches STUBIF, which serves no second `$FETCH`: the run stops at TWSF. 1,678,113 cycles for stages 3-6.

WJ4PFF and YTSP are not on this path, and SCNFCG stays 1.

**TASIGN was not passed.** The fetch needs TWS as BSS leaves it for the postprocessor (spec G6, not reconstructed). The path after the fetch is NOT TRACED:
- p.385 (PDF 135, in the ink) ll.1-5 send every card to YIO's UNCODE, except one KFI pattern, which loops back to YIODSO.
- An UNCODE error goes YIDCER -> YBCERR (p.392, transcription only).
- YBCERR's ll.50-52 go to WJC4G1 if no IOD card was read.
- Otherwise they go YC4C9 -> DECODE -> p.385 l.46 `B,TASIGN` with $15 = YCONCG.
- If TASIGN is reached, SCNFCG = 1 sends it to TA9 over the channel status table.

**The channel status table, read but not grafted.** On the overlap path (R2G_TAMPER=overlap), stopped at T N (021725.00), SXCHAN READ 0: TA9 walked from location 0, as inferred. That is now observed. The start-bench dump has the real tables:
- SXCHAN = 214724.00, count 36, over tables IPL built at 214515-214777.
- SMCP = SBAMCP = 214514.00, not the assembled 215000.00.
- About 1,200 other words from 214764 up differ, not classified.

Not grafted:
- Some unclassified words may point into the tables.
- The bench's CHOSEN `LIM,200000,214777` overlaps them.

Running TASIGN on IBM's tables needs the go bench started from the post-IPL image, or the tables taken together with their pointers.

**Run 2026-11-19** (`tests/check_bss_mcp_go.py` stage 7): the `$RET` into `*MAIN*` goes through MCP's own dispatcher. SIFAE (p.117 l.19) -> KFRONT -> CRETN -> MDRET (p.141) unprimes `$RESLD` (p.142 ll.1-15). Resume load's `$RET` reaches CRETBU (p.142 ll.41-51), which enters 000051.0 with SL = 0 and the PP's limits as boundaries. The compiled program is lost: no 7030 FORTRAN object deck or library code is held. So `*MAIN*`'s one-word entry is SCAFFOLD, `B,$MCP / ,$EOJ` (C22-6751 p.23's "good stop"). MCP's `$EOJ` then runs YJC4TT, YC4NO, YMPFCH and p.381's `,SKOM`, `,SLOG2` and `,SSPEOJ`. The output EOJ's `$W` (p.204 l.8) is held by K NO GO (p.179): the output unit's MOUNT/REW bit is on and the reminder sent (p.177 l.41, p.179 l.30), so MCP waits for the operator, and the run stops at KCHOPN (p.180 l.2). A model bug was fixed on the way: SIC + BD stored the counter against the pre-BD enable state (`decks/sic_bd_protected_store.strap`). Found then: the PP's upper limit came out as 10577, not 213766, because p.397 l.3's LX takes KSILO+8's count field (bits 28-45), while C22-6728-1 p.88 prints 8.32. (Settled the same day, below.)

**Run on, 2026-11-19** (`tests/check_bss_mcp_go.py` stage 7, the default since then):
- **The unit is real.** The held `$W` is on IOD 11, CT11 (channel 34, unit 0, UST 214772). IPL set its MOUNT and initial-mount bits (MCP p.79 ll.3-4) and asked for the OUTPT reel.
- **The bench acts only as the operator.** It mounts a blank reel and readies the unit, which on a 7030 is a channel signal (Reference Manual printed p.116, PDF 119). `StretchIO.operatorSignal` delivers it. MCP's tables are not touched.
- **MCP's receptor clears MOUNT.** The path is KSTORE p.122, KSIGNL p.124, KHUNT/KSTAB p.125, then p.126 l.5.
- **MCP prepares the reel.** Density, label read, backspace, label write and tape mark (pp.155-156, 183) come first. Then the `$W` writes buffer X, which holds p.17's map row for row as the job's listing (p.154 l.18). Last, the output EOJ writes a tape mark (p.164 l.33).
- **Job control then reaches ZJOBC1** (p.391 l.37), the wait for the next job card, after 2,561,915 cycles.
- **Two model gaps were fixed on the way:**
  - tape CONTROL's state-setting codes had been refused with EPGK (`decks/io_tape_control_modes.strap`);
  - WRITE TAPE MARK was not implemented (`decks/io_tape_mark.strap`).
- **SIT replaces ITAB.** `$IA` is now MCP's own SIT, except while the reconstructed BSS processor runs. The `$FETCH` hook at SIT+21 is still SCAFFOLD.
- **The PP upper limit is settled as KSILO+8.28.** C22-6728 (-0) printed p.197 prints "PP UPPER LIMIT 8.28", and MCP's LX/SC read bits 28-45. `decks/bss_7030.strap` now reads 8.28.
- **K NO GO's branch is l.29, not l.30.** l.30's `BB1` is assembled with the set-to-one modifier ("SET SWTCH"), so it writes SRMIND whenever it runs; a probe confirms the model does. At KCHOPN, SRMIND (uat1 bit 63) is still 0 (nooper run). So l.30 did not complete, and l.29's `BZAH` ("BRANCH IF TIME NOT ELAPSED") goes to KCHOPN: the reminder interval has not elapsed, and no reminder is typed. SRMTC and `$TC` were not read.

### R3. The FORTRAN runtime library as STRAP II subprograms (medium-large)

**R3a. ABI ruling** (repo D-2, Q2): SIC vs LVI. **Ruled 2026-12-02**, from
the pages below read in the ink (C22-6751 has no text layer; its printed
page = its PDF page, checked on p.33).

The sources, oldest first:
- **C22-6578 (Apr 1961)**, Problem 4.12 printed p.47 and 4.13 p.48: IBM's
  own 7030 examples call subroutines by `LVI, $15, $+1.0; B, EXP`, the
  argument words following (`decks/problem_4_12.strap`, `problem_4_13`).
- **C22-6751 (May 1963) printed p.31** [INK]: "The formal instructions
  passing control must be: `SIC, $X15` / `B, name` where name is the
  address of a word in the transfer vector". Arguments: "a consecutive
  series of full words, one for each argument, immediately following the
  invoking `SIC;B` instructions. Each word is in the form `VF, a1; VF, a2`",
  a1 "the location of the argument value", a2 "either identical to a1, if
  the argument is a single valued variable, or the first location of an
  array". Its own example of generated code for a CALL is `SIC, $X15` /
  `B, TVLOC` / `VF, L(6.7); VF, L(6.7)` / ...
- **C22-6751 printed p.32** [INK]: "A Function subprogram must always place
  its (single) result in the left part of the accumulator ($L)." A
  subroutine's nth result goes "in the location specified by the first 18
  bits of location (n-1).0($X15)". Return: "1. Restoring any altered index
  register. 2. Branching to the location immediately following the last
  word in the argument list ... `B, n.0($X15)`".
- **C22-6751 App. C, printed p.34** [INK], IBM's STRAP-coded subprogram for
  FORTRAN: `CNOP` / `LVI, $15, $+1.0` / `B, SIN` / `VF, ZERO` / `VF, ZERO`,
  then `ST(U), ANAME2` takes the result; it saves $0, $1, $15 and returns
  `B, 0.0($15)` (p.35, no arguments).
- **AD0642331 (MITRE, 1966) printed pp.58-59** (PDF 69-70) [INK], "the
  'calling sequence' compiled by FORTRAN upon encountering a CALL or
  Function reference with M arguments": `Y LVI, 15, $+1` / `Y+.32 B,
  FUNCTION` / `Y+1. VF, ARG1` / `Y+1.32 VF, SOMETHING 1` ... `Y+M.32 VF,
  SOMETHING M`. "The fact that 'B, FUNCTION' is, in fact, through a
  transfer vector is of no consequence; however, any other variation of
  this form (loading $15 several steps prior to the branch) is illegal."
  And p.59-60: SOMETHING is "always zero" unless the compiler stores a
  computed address into the call sequence (an indexed array element
  passed alone).

**The ruling.**
1. **Which form the compiler emitted:** the 1963 manual prescribes SIC;
   the 1966 report says the compiler it ran emitted LVI. Both are IBM's.
   The library (R3) must accept both, and the reconstructed compiler (R5)
   emits **LVI** for the DTIC-era release, the one CHITRAN ran under (the
   decks' LMAP option is post-May 1963, §2.2), and SIC only if a
   1963-release mode is ever wanted. That is a choice, recorded as such.
2. **What a callee may rely on** is what both forms guarantee: $X15's value
   field holds the address of the first argument word, which is the word
   after the B (so the pair starts on a full word: `CNOP`, as App. C
   writes it). It reads **a1 only**, the left half-word's value field
   (`LV, $r, k.0($15)` for argument k+1). a2 is not used: p.31 makes it a1,
   AD0642331 makes it 0.
3. **Not relied on:** $X15's value bits 19-23, and its count and refill.
   LVI writes the whole value field (Reference Manual printed p.24); SIC
   "causes the instruction counter contents to be stored in bits 0-18 of
   the half-word specified ... Other bits of the half-word are not
   disturbed" (Reference Manual printed p.41, PDF 44, read in the image),
   so bits 19-23 keep what $X15 held; the model does the same (measured,
   R3c finding 4).
   Neither touches count or refill, where p.23 puts the Program Table of
   Exits.
4. **Result** in $L for a FUNCTION (p.32); the caller stores it, as App. C
   does with `ST(U)`.
5. **Registers:** the callee restores every index register it changes
   (p.32, "imperative"); a FORTRAN-coded subprogram saves all 16 (p.31).
   $15 is the caller's link and is not preserved across a call.
6. **Return** `B, n.0($15)` for n argument words.
7. **Errors** (CHOSEN): a library routine that cannot compute leaves by
   `B, FLIBER` with $15 intact, after restoring its registers. Under MCP
   FLIBER is the bad stop, `B,$MCP / ,$ABEOJ` (p.23; App. C p.35); IBM's
   library's own error path is not held.

**MEASURED on the model** (a scratch deck, 2026-12-02; the regression
check comes with the routines, R3 below): with $15 first loaded with
`XW, 100.0, 12345, 54321`, both `CNOP; SIC,$X15; B,CALLEE` and `CNOP;
LVI,$15,$+1.0; B,CALLEE` enter with $X15's value = the argument word's
address (1002.0 and 1005.0), count and refill untouched. A `SIC` at a half
word stored the half word after its B (1008.32), so `B, 1.0($15)` landed
mid-word and the deck looped: the pair must start on a full word.

**R3b. Initializing routine** (FISIP*?), from p.23 [INK]. **Scoped
2026-12-02, not built: its one essential datum is not held.**
- What p.23 says: the compiler "inserts a call to an initializing routine
  as the first executable statement of each main program"; it is fetched
  from the library at load time; it "replaces the contents of the Mask
  Register with the required FORTRAN mask, and places the address of a
  Program Table of Exits (if required) in the refill field of $X15. This
  table is itself contained in the initializing routine, as are any
  correction routines accessed through the table." Before it runs, MCP has
  put the interrupt table address in cell 2, "the standard MCP mask (all
  maskable interrupts except IF off)" in cell 12, and zero in $X15's
  refill ("the absence of a Program Table of Exits").
- What the map says: `FISIP*` is **7 words** (length column 000007),
  entry column 000001.0 (§R2a's table, C28 p.17 [REPO-INK]); the entry
  column is relative to the origin, as *MAIN*'s 000010.0 + origin 41 gives
  SICBU's 000051.0 in R2a's oracle, so the entry is its word 1. Seven words hold a mask load, a
  store into $X15's refill and a return, but not a table of exits plus
  correction routines; so the installation C28 shows ran without a PTE
  (p.23's "if required"), if FISIP* is this routine (name-based
  inference).
- **Not held: the FORTRAN mask's bits.** Neither C22-6751 nor C22-6728-1
  (as read so far) prints it. Building R3b now would invent its only
  datum. Next step: search C22-6728-1's interrupt chapters and the MCP
  listing for the mask FORTRAN jobs run under (whether MCP keeps a mask
  per problem program is NOT checked; p.23 says the routine *replaces* it, so the value may
  be visible as a constant in MCP's job setup if FORTRAN's mask was
  standard). Until found: a 7-word CHOSEN routine that stores MCP's own
  mask back (a no-op on the mask) and zero into $X15's refill, labelled
  so, is the honest stand-in.
- Oracle: mask and $X15 after entry against p.23's text; the size, 7 words,
  against C28 p.17.

**R3b, the search (2026-12-24): the FORTRAN mask is not held. A labelled
stand-in is built** (`decks/fortran_lib/init.strap`, FISIP; checked by
`tests/check_fortran_iocs_job.py`).
- **Searched:** C22-6751 (whole, text; p.23 read in the ink); C22-6728-1 (every
  "mask" in the text; p.14 in the ink) and C22-6728; C22-6678-1 (every "mask";
  pp.22-23 and 26 in the ink); N22-0085; J22-6559; C28-6379-0; C22-6729;
  X28-6131; the transcribed MCP listing decks (every MASK and every FORTRAN);
  the text layers, poor ones, of the DTIC reports and of docs/chm. **No
  document says which bits FORTRAN's mask has.** The LASL reports have no copy
  in this checkout and were not searched.
- **What MCP does have, now from three sources that agree:** a problem program
  starts with bit 21 (IF) alone among the maskable part 20-47. C22-6751 p.23;
  C22-6728-1 p.14 ("the IF mask bit, 21, must always be left as one"); and
  IBM's code, MCP listing p.386 ll.14-17, which zeroes the PP's lower registers
  and then sets SLRBU+9.21, "SET IF MASK TO ONE". MCP keeps no mask per
  language.
- **What the documents imply about the lost bits.** C22-6678-1 p.26: with no
  Program Table of Exits, a maskable interrupt that is masked on prints its
  name and location through the output program, and more than 50 end the job.
  FISIP*'s 7 words cannot hold such a table (p.26: three save words, the
  pattern, a word a bit) beside the mask and the code. So, IF FISIP* is this
  routine, every bit in FORTRAN's mask prints a line when it rises. No such
  line is in any of the four printed runs in decks/fortran/.
- **One bit that follows: LS (26) was off in NECKLACE's run**, INFERENCE under
  the same IF. Its cycle 1 computes PISQ16*XKR*R4*(DUB-DUSUM(I))/VR(I) (cards
  175-179) with DUB = DUSUM(I) = 2.900047E-02 in regions 1-3 and prints DQ OUT
  = .000000E 00: a subtraction of equal nonzero numbers, which sets LOST
  SIGNIFICANCE (Reference Manual printed p.46, text layer), however it is
  compiled.
- **The stand-in** stores MCP's own mask and a zero refill: a no-op on both,
  3 words. `FIMSK` is the word to replace when the mask is found.

**R3c. Math: ALOG, SIN, COS, EXP, ATAN, TANH, SQRT and the `**` helpers.**
- Sources: C22-6578 §4.9-4.11 (IBM's own 7030 code), CHM 102633965.
- Oracle: printed C22-6578 results; DTIC numeric outputs.

**R3c, the record (2026-12-02): the routines CHITRAN calls, on the model.**
`decks/fortran_lib/` (README there), checked by `tests/check_fortran_lib.py`
(in the suite, its own section): one deck, a generated driver (SCAFFOLD)
calling every routine through a transfer-vector word, LVI and SIC forms
alternating, a2 = a1 and a2 = 0 alternating, $0-$14 sentinel-checked.
CHITRAN's cards call SQRT, ALOG, ATAN, FREQ and BOOL; no EXP, SIN, COS or
TANH (T1-T11, CHI, TRAN).
- **SQRT is not a library routine:** p.15 Fig. 2 lists it among the 21 open
  (in-line) functions. The driver compiles `L(N),x / SRT(N),$L` (STORE
  ROOT, Reference Manual printed pp.94-95). 17 cases, worst 0.91 units;
  8 of them are CHITRAN's SDEV arguments SUM2/(N-1) (host-computed from
  its input), and all 8 printed STANDARD DEVIATIONs (E14.8) equal the
  model's root rounded to 8 digits.
- **ALOG:** C22-6578 Problem 4.10's printed kernel (`problem_4_10.strap`),
  labels prefixed, Q and QQ corrected to 1/sqrt2 (the ink's
  1/1.41421356205080 makes every result low by 2.28E-10; it is an
  injection). Entry, exit and the x <= 0 error exit RECONSTRUCTION. 15
  positive cases within 3.00 units of problem_4_10's measure; 0 and -1 take
  FLIBER. CHITRAN's two LN X listings (PRINT1 after T2 = ALOG(X), 275
  cells, 273 readable) are reproduced cell for cell by the model's ALOG
  of the 125 distinct tape values, ROUNDED to 8 digits (truncation would
  match only 147): 273 of 273. C22-6578 is IBM's examples book, so this is IBM's printed 7030
  logarithm, not IBM's library ALOG (not held).
- **ATAN:** RECONSTRUCTION (reduction by 1/x and pi/6, 12-term series). 17
  cases, worst 1.62 units. No printed oracle: the run held used
  transformations 1 and 2 only, so no ARCSIN value is printed.
- **FREQ:** RECONSTRUCTION of Phi = 1/2 + phi(x) S(x) (A&S 26.2.10), with
  C22-6578 Problem 4.11's printed EXP as its kernel, called by C22-6578's
  own `LVI,$15,$+1.0;B,EXP`. Against host Phi: 227 cases within 32 units of
  2^-49 (worst 23, at x = -8.9, where the cancellation of 1/2 against phi S
  returns -4.1E-14: a NEGATIVE probability; below about -6 the routine is
  good only absolutely).
- **BOOL:** RECONSTRUCTION, `LWF(U)`: LOAD zeroes the flag bits (printed
  p.88) and STORE writes them back from $SB 5-7 (p.90), so a plain load
  would drop the last character's low three bits. 26 CHITRAN literals and 3
  extreme words round-trip all 64 bits; FORMAT 7's heading over TDENT reads
  "TRANSFORMATION X TO X." and "... TO LN X." as printed.

**Findings (MEASURED).**
1. **NWL's FREQ is not Phi.** Kolmogorov run 1 (AD0665291 PDF p.30,
   printed p.24, read in the ink; the F column checked against both
   printed difference columns by `check_fortran_lib.py`; the U column was
   checked linear in X(J) to 1E-11 in scratch, not in repo): printed
   F(J) - Phi(U(J)) runs from +1.71E-6 at U = -.671 through +7E-8 at
   -.023, -2.3E-7 at .141, -2.23E-6 at 1.18 to -5E-8 at 3.13: smooth, one
   sign each side of 0. No A&S form (26.2.16-19, 7.1.25-28) fits; the best
   one-parameter fit, Phi(u(1 - 7.57E-6)), leaves 4.5E-7 (these fits were
   host scratch, not in repo), nowhere near 12
   printed digits. The model's FREQ matches all 18 printed F(J) to 2.5E-6,
   and `check_fortran_lib.py` prints each difference as a FINDING.
2. **CHITRAN's THEO FR**, replayed from its own input
   (`tests/check_fortran_lib_chitran.py`) with the model's FREQ: 131 of 143 readable
   cells agree after print rounding, the same as host Phi; the 12 others
   (pinned) are where NWL's FREQ error shows in the third decimal. With
   Phi(u(1 - 7.57E-6)) 138 of 143 would agree (host scratch, not in repo): consistent with
   finding 1, still not the routine.
3. **COMPARE with zero is not a sign test on the 7030.** Printed p.90:
   operands more than 48 apart in exponent are judged "by exponent and
   fraction sign", zero included, so 1E-20 compares LOW against 0. The
   first ALOG sent 1E-300 to its error exit and the first ATAN returned
   ATAN(1E-20) = -1E-20; both now test the sign bit (BB) and ALOG the
   leading fraction bit. Likewise ADDing a true zero (exponent 0) to a tiny
   number keeps only the 96-bit window (p.89): ATAN skips the +0.
4. **SIC's store is 19 bits** (Reference Manual printed p.41: bits 0-18,
   "other bits ... not disturbed"). With $15 = 100.31 before the call, `SIC,$X15`
   left value 1012.31 (bits 19-23 kept), LVI 1009.0. Harmless for word and
   half-word operands and for `B,n.0($15)`; a callee using $15 for a
   bit-addressed VFL operand would see the stale bits (R3a item 3).

Injections: `check_fortran_lib.py`'s header (11 measured; one survives,
named there as the FREQ check's floor).

**R3c, the rest (2026-12-24): EXP, SIN, COS, TANH and `**`.** Run on the
functional emulator (`stretch/emu`); **not yet run on the Bluespec model**.
`decks/fortran_lib/` exp, sincos, tanh, power (README there); checked by
`tests/check_fortran_lib_math.py`, whose header holds the bounds and the
injections.
- **Which functions are closed** (C22-6751 pp.15, 17, 24, read in the ink):
  p.17's six (ALOG SIN COS EXP ATAN TANH) and nothing else named. MOD, AMOD,
  INT, IFIX and SQRT are open (p.15 Fig. 2), and p.24 puts the integer
  product's double-precision operations in "the generated code". So no closed
  helper is needed for integer multiply, divide or MOD. `**` is not mentioned
  in either list; that it went to closed routines is an INFERENCE, and the
  names XPII, XPRI, XPRR are CHOSEN. p.6 rule 4 excludes integer\*\*real.
- **Kernels.** EXP: C22-6578 Problem 4.11 as printed. COS: Problem 4.9
  Method 1 as printed, with its last store given the floating-point dds that
  problem_4_9_method1.strap shows it needs. The sine series, the reduction by
  a 96-bit 2/pi, TANH and `**` are RECONSTRUCTION.
- **Printed oracle for real\*\*real: NECKLACE.** RADMAS's R(I) = RA3A\*\*B
  (B = 1.0/3.0) from the data deck: 11 of 11 printed 7-digit values. FUNCTION
  CP's UX\*\*0.2027 and UX\*\*0.3066 against the SP HT rows, with U = TEMP -
  DULEAK: all 46 cells within the rounding of the two printed numbers. These
  pin the value, not IBM's algorithm.
- **Nothing printed pins EXP, SIN, COS or TANH.** The decks that call them:
  BI-CHI and Kolmogorov use SIN and COS as optional data transformations their
  printed runs do not select; NECKLACE's EXP is KPWR=1 and the sample runs
  KPWR=2; HOTFLO has no printed line output. No deck calls TANH.
- **FINDING: a zero needs its own test.** p.24 warns of zeros with arbitrary
  exponents. The printed EXP kernel's first COMPARE judges such a zero by its
  exponent: e\*\*(0 with exponent 300) took the error exit. Every routine
  here tests the fraction.
- **FINDING: IBM's library ALOG is not our ALOG to the last bits.**
  Kolmogorov's run 2 printed ln(-750 + 751) as `.43231173E-14`
  (decks/fortran/README.md). Our ALOG(1.) is .53290705E-14. Near 1 the
  C22-6578 kernel can only return multiples of 2\*\*-49 = 1.776E-15, and the
  printed value is 2.434 of them; with 1/sqrt2, 2/sqrt2 and ln2 each a unit
  up or down, the argument a unit either side of 1, and the last product
  double, none of 48 variants gives it (a host script, not in the repo). So
  either the library's ALOG was another routine, or the argument was not
  within a unit of 1.

**R3d. IOCS family.** (The CHITRAN slice is scoped below, "R3d for
CHITRAN".)
- Format conversion (E, F, I, A, H, X, /, run-time FORMAT arrays), list I/O, system reader/printer/punch through MCP, binary blocked tape/disk, decimal tape, END FILE/BACKSPACE/REWIND, dynamic `$CHEX`.
- Sources: C22-6751 pp.10-13, 23-27; C22-6678-1 MCP I/O; MCP listing IOCS.
- Analogue: 9F00 "FORTRAN COMMON I/O PACKAGE" (2,769 lines) and library 9IOH/9IOS, for decomposition only.
- Size: about 1500-2500 words. IOCS* is 1567 words in C28 p.17's map [REPO-INK].
- Oracle: **the DTIC decks' printed outputs and LA-3416's "LISTING OF INPUT CARDS AND PRINTED OUTPUT"** [DL, grep], compared column for column.

**R3d for CHITRAN: the IOCS slice, scoped 2026-12-02 (a plan; nothing
built).** What CHITRAN's cards ask of IOCS
(`decks/fortran/ad0646577_chitran.cards`), in the order to build it:
1. **Output conversion, through the system printer** (`3D IOD,$PRINTER`).
   PRINT with FORMATs holding E15.8 / E14.8 (FORMAT 93, 30, 8), F-, I- and
   A-fields (2A8,A4,3A8 in FORMAT 7), H literals, X, `/` and the carriage
   character. The printed output fixes the 7030 conventions the README
   records: a leading `0.` for a positive F value below 1 but `-.5953`,
   zero as `.00000000E 00`, a zero exponent as `E+00` or `E-00` by the
   mantissa. *Oracle:* PRINT1's listing of all 275 observations in E15.8
   (output PDF pp.32, 37), digit for digit, then every table line.
2. **Input conversion with a FORMAT read at run time.** `READ 400,FORM`
   (FORMAT(10A8)) reads `(8F10.0)` into FORM(10) as A8 words (deck lines
   22-23); `READ(TAPE,FORM)(OBSERV(I),I=1,NOBS)` (line 120) then uses the
   array as the format (C22-6751 p.11 [OCR]). Needs a FORMAT scanner that
   works on A8 text at run time, so the compile-time FORMATs should be
   kept in the same text form (CHOSEN: one scanner for both). I-fields for
   the control cards (FORMAT 100, 16I5; 101, 5X,15I5/((16I5)), with the
   group-repeat rescan). *Oracle:* the DATA check's MEAN and SD
   (`verify_fortran_decks.py`), now computed on the model from the
   converted values.
3. **Binary disk, sequential, as a pseudo tape** (`12B IOD,DISK,,,2899`,
   `10B IOD,DISK,,,101`): `WRITE(10) NOBS,INTOV,NOINT,(INTER(K),K=1,NOINT)`,
   `READ(10)...`, `WRITE(12)(OBSERP(I),I=1,NOBS)`, `READ(12)...`,
   `REWIND 10`, `REWIND 12`. p.27 [OCR] gives disk's END FILE / BACKSPACE /
   REWIND as a pseudo tape mark, previous record and first arc; the IOD's
   fourth field (2899, 101) is read as a size in arcs or tracks (to be
   settled from C22-6751 pp.25-26 and C22-6678-1's IOD card, in the ink).
   The model has disk (`io_disk_image`). *Oracle:* the pooled tests 4 and
   8 read back what tests 1-3 wrote: their printed MEAN = 0 statistics and
   frequencies.
4. **The decimal tape read through MCP** (`5D IOD,TAPE,,,,EVEN,,SAVE`,
   `REEL,PUL`): `READ(TAPE,100) IDENT` and the run-time-FORMAT read,
   80-character records of tape 4156 (`ad0646577_chitran.tape4156`),
   unblocked decimal, 1-17-word records (p.26 [OCR]). The first operation
   on each IOD issues `$CHEX` (p.23), with IOCS's I/O Table of Exits;
   `REWIND TAPE` after each transformation (line 72). End of
   data on the system reader is a good stop (p.23). Needs MCP's `$CHEX`,
   `$READ`/`$WRITE` paths for a tape IOD, which the BSS/MCP work (R2b) has
   run only for the system units. *Oracle:* the sample listings (tape
   values) and the IDENT lines ("SAMPLE NO. 1").
- Sources, all to be read in the ink before coding: C22-6751 pp.10-13
  (I/O statements, FORMAT), 25-27 (IODs, devices, disk as tape); C22-6678-1
  and C22-6728-1 for `$CHEX`, `$SPR` and tape IODs; the MCP listing.
  Analogue for decomposition only: 7090 9F00 and 9IOH/9IOS.
- Size: the whole IOCS* is 1567 words (C28 p.17); this slice is perhaps
  half: the two conversions and the FORMAT scanner are most of it.
- First step when this is picked up: item 1 as a STRAP fragment beside
  this directory's routines, called by the convention R3a rules, with the
  printed listing as its oracle; no MCP needed until item 4.

**R3d items 1 and 2: BUILT 2026-12-02** (`decks/fortran_lib/iocs_fmt.strap`,
`iocs_out.strap`, `iocs_in.strap`; the fragments' headers and the
directory README hold the rules, the findings and the injection record).
- One FORMAT scanner for compile-time and run-time FORMATs, as CHOSEN above:
  every FORMAT is kept as A8 text from its "(". The calls are CHOSEN (IBM's
  IOCS* calling sequence is not held): one R3a call per list item (`IOWS` /
  `IOWI` / `IOWE` out, `IORS` / `IORI` / `IORE` in), so an implied DO's limit
  can be read earlier in the same list. The record is a 17-word `$SPR` line
  (C22-6678-1 p.20), its carriage byte translated by C22-6751 p.13's rule;
  the loading deck's FIOPUT / FIOGET move it (under MCP, item 4: `$SPR`
  and the tape read).
- Item 1 oracle (`tests/check_fortran_iocs_out.py`): all 350 printed lines,
  character for character. Every literal and every round-trip field agrees.
  The 4 observation listings (275 x, 275 ln x, E15.8) agree digit for digit
  from the tape and exact ln. The 41 independent fields that differ are all
  the host replay: FREQUENCY bin edges (28) and NWL's FREQ (13). The suite
  runs all lines but the tables of tests 2, 3 and 5-8 (13.4M model steps,
  2 min); `--full` runs all (27.7M steps, 4 min).
- The output fixes one convention the README had not explained: a zero
  decimal exponent prints with the sign of the BINARY exponent (`+00` for
  |x| >= 1/2, `-00` below; all 9 such cells), INFERENCE.
- Item 2 oracle (`tests/check_fortran_iocs_in.py`): CHITRAN's reads replayed
  on its cards and tape. `(8F10.0)` is read into FORM under `(10A8)` and then
  used as the observations' FORMAT. The DATA check's 8 MEAN / STANDARD
  DEVIATION lines, computed on the model from the converted values (LN X
  through alog.strap), print as the transcription (1.9M steps, 24 s).
  FORMAT 101's rescan is on a synthetic card set, since the real pool card
  stops at NOINTP = 1.

**R3d item 3, disk as a pseudo tape: PLAN (not built), 2026-12-02.**
- The IOD fourth field is SETTLED from C22-6751 p.26, read in the ink.
  Figure 6 prints `B IOD-name IOD, DISK, exit, channel, number` with
  "Number specifies the number of disk arcs to be reserved for this
  symbolic file". Figure 8 prints `IOD, DISK,,,n`.
  - So CHITRAN's `12B IOD,DISK,,,2899` reserves 2899 arcs, and `10B
    IOD,DISK,,,101` reserves 101 arcs.
  - An arc is 512 words (`docs/disk_subsystem.md`, quoting the disk
    manual). That is 1,484,288 and 51,712 words; together, 3000 of the
    4096 arcs.
  - Also on p.26: "an attempt to read or write beyond the limits of the disk
    file will result in an abnormal termination".
  - p.25 rules 1-2 settle N3's unit suffix: a binary-type IOD (disk or
    binary tape) has "the decimal value of unit, followed by a B", and a
    decimal-type IOD is followed by a D.
- p.27: END FILE, BACKSPACE and REWIND on disk write a pseudo tape mark,
  go to "the start of the previous logical record", and go to "the first
  arc of the given disk file". Binary tape records are "automatically
  blocked" (p.25). How a logical record is laid out in the arcs is not
  printed anywhere held: CHOSEN, to be written down before coding.
- Build order:
  1. `iocs_bin.strap`. `IOBWS` / `IOBWI` / `IOBWE` write one logical record,
     a word count then the words, packed into the file's arcs through a
     512-word buffer. `IOBRS` / `IOBRI` / `IOBRE` read one back; a short
     list skips the rest of the record. `IOREW` goes to arc 0 of the file.
     The arcs move through a deck hook FIODSK (read or write one arc),
     like FIOPUT.
  2. The test, `check_fortran_iocs_bin.py`, first without MCP: the hook
     copies arcs to and from a memory image.
     - Oracle: CHI's own sequence. `WRITE(10)` the control cards and
       `WRITE(12)` each sample's OBSERP, then `REWIND`, then `READ` them
       back and pool them (lines 116, 144, 189-192). Then tests 4 and 8:
       MEAN = 0, and the pooled SD printed as the transcription (FORMAT 30
       through item 1).
     - Also an injection for a record that crosses an arc.
  3. Then the model's disk (`io_disk_image`, `decks/io_disk*.strap`) under
     FIODSK: one arc per channel command, as the IOD's reserved arcs
     place it. The arc numbers MCP assigns come with item 4's `$CHEX`.

**R3d item 3: the readings re-checked and the layout CHOSEN, 2026-12-03
(written before coding).**
- Re-read in the page images (printed page = PDF page for all four):
  - p.14, the statements. Binary READ: "If the list calls for less data
    than is present in the logical record being brought in, then the
    remaining, unread, data is spaced over." Binary WRITE: "The output
    of a single WRITE statement is considered to be just one logical
    record." REWIND on a disk file: "the meaning here is to locate the
    first arc of the file." BACKSPACE moves back "one logical record".
  - p.24, Group 2: READ (u) list / WRITE (u) list, "u is a fixed point
    integer or variable", tape or disk by the IOD cards.
  - p.25, rules 1-2 (a binary IOD's name is u then B), and "Binary tapes,
    which are automatically blocked in the FORTRAN system".
  - p.26, Figure 6 "Number specifies the number of disk arcs to be
    reserved for this symbolic file"; Figure 8 `IOD, DISK,,,n`; "an
    attempt to read or write beyond the limits of the disk file will
    result in an abnormal termination of the object program". Also: a
    decimal tape has "No control information ... generated", so the
    binary, blocked form does carry some, which the page does not print.
  - p.27, Group 4: END FILE, BACKSPACE and REWIND on disk give "the
    writing of a pseudo-tape mark, the location of the start of the
    previous logical record, and the location of the first arc of the
    given disk file, respectively".
- p.14 is silent on a list LONGER than the record. CHOSEN: fail loud
  (FLIBER), like the other errors.
- **THE LAYOUT IN THE ARCS, CHOSEN** (no held source prints it):
  - A file is a stream of words through its reserved arcs, arc k of the
    file holding stream words 512k .. 512k+511, packed with no gaps.
  - A logical record (one WRITE) is one or more SEGMENTS. A segment is a
    control word then its data words, all in one arc. A record whose
    words reach the end of an arc ends its segment there and goes on in
    a new segment at word 0 of the next arc. A segment can hold 0 data
    words: a control word on an arc's last word, or the empty record.
    The control word is in the same arc as its words, so it can be
    filled in when the segment closes, in the buffer, before the arc
    is written.
  - The control word, laid out as an index word (value, count and
    refill fields), so the index instructions can build and read it:
    - value field (bits 0-23): the segment's data words, as n.0;
    - count field (bits 28-45): flags, 1 = the record's first segment,
      2 = its last, 4 = a pseudo tape mark (END FILE; RESERVED, not
      written, and a READ that meets one fails loud);
    - refill field (bits 46-63): the data words of the segment just
      before it in the stream, 0 at the file's start. It is there for
      BACKSPACE (step back over control word and words, then on back to
      a segment flagged first) and is written and checked now, though
      BACKSPACE itself is not built.
  - The end of the data is kept in the file's table entry, not on the
    disk: the stream position after the last WRITE. A WRITE ends the
    file there (sequential, as a tape); a READ at or past it fails loud.
- **THE CALLS, CHOSEN**, by R3a, one per list item as for the formatted
  ones: `IOBWS` a1 = the unit's address (the FORTRAN integer u, or a
  literal holding it) / `IOBWI` a1 = the item / `IOBWE`; `IOBRS` /
  `IOBRI` / `IOBRE` the same for READ; `IOREW` a1 = the unit.
- **THE FILE TABLE, CHOSEN**: the loading deck defines `FIOTAB`, the
  number of files then 8 words per disk IOD: the unit (a FORTRAN integer,
  the IOD name's u), the file's first absolute arc, the arcs reserved
  (the IOD's fourth field), the position (arc in the file, word in the
  arc), the end of the data (the same), and the last segment's data
  words. The first arcs are SCAFFOLD (the test places the files); MCP
  assigns them, with item 4's `$CHEX`.
- **ONE ARC BUFFER, CHOSEN**: every READ and WRITE statement starts by
  reading the arc at its file's position (the buffer may hold the other
  file's arc: CHI alternates READ(10) and WRITE(12), lines 116 and 144);
  a WRITE writes the arc back at each crossing and at its end. The next
  arc, when a WRITE crosses into it, is not read first: its words after
  the write point are past the end of the data.
- END FILE and BACKSPACE are not built and have no entry: a compiled
  call to them has nothing to reach. `REWIND TAPE` (main line 72) is a
  decimal tape, item 4: `IOREW` fails loud on a unit with no disk IOD.

**R3d item 3, steps 1-2: BUILT 2026-12-03** (`decks/fortran_lib/iocs_bin.strap`,
`tests/check_fortran_iocs_bin.py`, in the suite; the directory README and
the test's header hold the record).
- What was checked on the model, with the disk hook FIODSK copying arcs
  to and from a memory image:
  - CHI's sequence: WRITE(10) in the main; REWIND; READ(10) and
    WRITE(12) alternating; then the pooled REWIND 12 / READ(12).
  - Every word read back is bit for bit what was written.
  - Tests 4 and 8's FORMAT 30 line (MEAN = 0, the pooled SD) and FORMAT
    8 line print as the transcription.
  - The pooled FREQUENCY columns are counted on the model from the words
    READ(12) brought back.
  - The image is parsed as the CHOSEN layout.
  - Synthetic records cross arcs, and each fail-loud case fails once.
- The pooled SD comes from SUM2P in memory, as CHITRAN computes it. It
  meets the disk only through READ(10)'s NOBS. The disk's real oracle is
  the FREQUENCY column. Test 8 agrees in 40 of 40 cells.
- **FINDING:** test 4 agrees in 36 of 40. In rows 12-13 and 36-37 an
  observation lands one interval higher on the model.
  - The words read back are exact, so this is the bin-edge arithmetic,
    not the disk. Either the model's floating point or the CHOSEN reading
    of the compiled JJ (truncation by an unnormalized add) differs from
    the 7030.
  - It is pinned (FREQ_DIFFER) and open: decks/fortran/README.md's
    "fingerprint of 7030 floating point". The IEEE host replay differs at
    rows 4-5 and 12-13.
- 9 injections, all caught (B1-B9, the test's header).
- **Next: step 3**, the model's disk (`io_disk_image`) under FIODSK. It
  was not attempted this round. Steps 1-2 took the session's time, and
  the arc placement waits on item 4's `$CHEX` anyway.
- Still open in R3d: item 4 (the decimal tape and `$CHEX` through MCP),
  END FILE and BACKSPACE (the layout already carries their fields), and
  the test-4 FINDING.

**R3d item 4, the decimal tape through MCP: readings and CHOSEN rules,
2026-12-03 (written before coding).**
- Read in the page images (printed page = PDF page in C22-6751 and
  C22-6678-1; C22-6728-1 likewise):
  - C22-6751 p.23: IOCS "will perform the necessary $CHEX operation for
    any given IOD-defined device, at the time that the first operation for
    that device is encountered"; the I-O Table of Exits "is located inside
    the IOCS Subroutine". MCP "expects the address of an I-O Table of Exits
    to be punched on each IOD card loaded, or, at worst, set up by a $CHEX
    pseudo-op before any activity on an I-O device".
  - C22-6751 p.25: rule 2 (a decimal IOD's name is u then D); rule 3, an
    IOD "will be assigned an I-O reference number equal to its relative
    placement in the IOD-deck excluding pseudo-IOD's"; the exit field of
    a FORTRAN IOD is void ("the compiling system will delete the field").
  - C22-6751 p.26: a decimal tape "is not blocked; each WRITE statement
    creates a series of records, from 1 to 17 words in length, which are
    not only logical, but also physical records on tape. No control
    information is generated". Mode and density may be void.
  - C22-6678-1 pp.8-12: the IOD card (I-O reference number in columns
    63-66, absolute exit 67-72, both punched by the processor); the TAPE
    IOD's fields; disposition SAVE "Dismount in any case"; the REEL card,
    PUL = "Protected, unlabeled" (p.11); the table space above the upper
    limit, K + 7I + 9U + 2R + 1 words (p.10).
  - C22-6678-1 p.15 (the six-word table of exits; status bits .09-.13),
    p.16 (the auto-stacked mode; $15 zero in a fix-up), p.17 ($WAIT,
    $RET), p.18 ($CHEX), p.43 ($RD and its status bits for a tape),
    pp.47-48 (Figs. 4-5: MRD, then MWAIT, then the status tested in
    EXIT+1; EXIT DR(N),2 and four MRETs).
  - C22-6728-1 p.56 (PDF 56, bypass I-O assignment: the IOD cards are
    strung out from YIODSO "until the first binary card is encountered",
    then YC4C9 to WJC4G "the decoding of the IOD and REEL cards, the
    actual I-O assignment, and the construction of tables by Move"),
    p.71 (Figure 33, the Decode routine), pp.72 and 79 (Assign and Move).
  - MCP listing, from the landed, !CHECKed transcriptions (not re-read in
    the ink this round): p.169 (CCHEX: NEXIT checked against the PP's limits and
    stored in the file area, STOELO), p.177 (KFRONT: the reference number
    against SMAXRN, the PP I-O location table at SBAPP, the unit and file
    areas; l.41 holds every op, $CHEX included, while the unit's MOUNT or
    REW bit is on), p.385 (YIO, YC4C9, DECODE, TASIGN, TMOVE).
- **CHOSEN** (no held source prints them):
  - **FIOREF**, the loading deck's unit table: word 0 the number of
    entries (n.0), then two words a decimal tape IOD, the unit (a FORTRAN
    integer) and its reference number (n.0, value field), bit 63 of the
    second set once `$CHEX` is given. The numbers follow p.25 rule 3; for
    CHITRAN (2D, 3D pseudo; 5D, 12B, 10B) 5D is 1.
  - **IOTOE**, IOCS's one table of exits: four `$RET`s, as Fig. 4; the
    status is judged after `$WAIT`. EOP alone is a record. Anything else
    (EPGK, UK, EE, no EOP) fails loud through FLIBER. Fig. 4's UK retry is
    not built.
  - **The record in core:** frame i is bits 6i..6i+5 of the buffer
    (Reference Manual printed p.130); its BCD code is the A8 code with two
    zero bits in front (`iocs_fmt.strap`'s codes). A zero frame cannot be
    written in even parity, so it is the exchange's fill: a blank. Eighty
    characters are taken.
  - **SCAFFOLD, the read count:** 8 words (480 bits and 32 of fill).
    IBM's IOCS would ask for p.26's 17 words and the gap would end the
    read; the model's reel has no gaps (StretchTapeSource "no
    variable-length records"). So the reel holds each record in 8 words,
    the fill zero. Needed to lift it: inter-block gaps in the model's tape.
  - **The IOD and REEL cards on TWS** ahead of the compiled program, as
    the compiler chain would leave them (C22-6728-1 p.56's bypass flow
    reads them through YRDFSO before the first binary card). SCAFFOLD, as
    TWS itself is (the reconstructed BSS does not write it).

**R3d item 4, first slice: BUILT 2026-12-03** (`decks/fortran_lib/iocs_tape.strap`,
`tests/check_fortran_iocs_tape.py`). The go job of `check_bss_mcp_go.py`
with the two cards on TWS; *MAIN* enters IOCS; `READ(TAPE,100) IDENT` and
`READ(TAPE,FORM)` of sample 1 go through MCP; the DATA check prints output
line 29 from the values MCP read. MEASURED along the way (PC logs):
- **IBM's job control takes the cards.** YIODSO → YIO/UNCODE (YIODC,
  YREELC) → YC4C9 → DECODE (LDECOD) → TASIGN → TMOVE → resume load.
  TASIGN assigns channel 34 unit 2: the console types `MOUNT - REEL NUMBER
  04156 ON CHANNEL 34 UNIT 2`, and the operator readies unit 2 at KCHOPN.
- **TMOVE needs SMAXUB.** Without it TMOVE rejects the job at p.431
  ll.41-45 (TMX1 = 4, the reel pool past TBAMCP = SMAXUB = 0). SMAXUB's one
  writer is the LIM card's conversion (p.272 l.45). The go job plants that
  card's SLRBU and SBAPP but never needed SMAXUB, because it has no IOD.
  **SCAFFOLD:** SMAXUB is planted as `LIM,200000,214513` would leave it.
  STERMI is 236464 > 200000, so l.35 takes YUCLLC and l.44 loads SMCP
  (214514.00). To lift it: a LIM card on TWS, so that YLIMC writes it.
  [LIFTED 2026-12-03, but not that way: a LIM card on TWS is refused; the
  PC area's LIM card in the go job's stage 2 does it, third slice.]
- **The printed REEL card makes a scratch reel.** p.46 (PDF p.50, read in
  the ink) prints `REEL,PUL` with no number. TMOVE p.429 l.25 ("BYPASS
  PROTECTION IF SCRATCH") takes a blank number for scratch: the label bit
  is set and SSYSTM stays on. So RVFY (p.183 l.5) reads a label, RV3SCR
  finds the scratch number, and since the op is not `$W` KILEGL fakes
  EPGK (p.184 l.5). The first `$RD` ends with EPGK, "First operation to
  scratch tape" (C22-6678-1 p.43). **CHOSEN:** the reel number 04156
  (this project's name for the tape; printed nowhere we hold). With a
  number, an unlabelled reel resets SSYSTM (p.429 ll.36-38) and RVFY skips
  the verify (p.183 ll.5-10). How NWL's run got past this is open: a
  number cut from the listing, or a different MCP level.
- **MCP's calls,** named by each trap's parameter: `CHEX RD RD RET WAIT`,
  then `RD RET WAIT` per record.
  - The first `$RD` is held at KNOGO until the unit is ready, and the PP
    gives it again.
  - Each record's end runs IOTOE's normal exit before the PP's `$WAIT`.
  - After the last record the status is EOP alone, and IOTOE word 0 holds
    reference 1.
- **Left (in order):**
  1. REWIND TAPE after each transformation (`$REW`). BUILT: the second
     slice, below.
  2. FORM and the data card through the system reader (`$SCR`), not
     planted.
  3. Inter-block gaps in the model's tape, so that IOCS can ask for p.26's
     17 words.
  4. The UK retry.
  5. A LIM card instead of the SMAXUB plant.
  6. R3d item 3 step 3 (FIODSK on io_disk_image).

**R3d item 4, second slice: REWIND TAPE, BUILT 2026-12-03**
(`iocs_tape.strap` IOTREW, `iocs_bin.strap` IOREW's dispatch,
`tests/check_fortran_iocs_tape.py`). The CHOSEN rules below were written
during the build, not before it.
- Read in the page images (printed page = PDF page):
  - C22-6751 p.14, REWIND: "The REWIND statement causes the object
    program to rewind the symbolic file identified by 'unit.' If 'unit'
    is defined to be a disk file, then the meaning here is to locate the
    first arc of the file." The device "depends upon the running time
    value of 'unit'" (p.14, decimal READ), so the choice is made at run
    time: CHITRAN's `REWIND TAPE` has TAPE a variable.
  - C22-6678-1 p.45, Rewind: `B,$MCP / ,$REW / ,IODNAME(I) / (Return)`;
    status EPGK (disk, console, reader, punch, printer), UK, **CS "$REW
    completed and new tape at load point"**; $REWS, None.
  - Reference Manual printed p.132 (PDF 135): after a REWIND "the unit is
    not ready. When the operation is completed, the unit automatically
    becomes ready and sends a channel-signal indication."
  - MCP listing: p.165 ZREWST (sets SREW, gives `REW(SEOP)`); p.177 l.41
    holds every op on the unit while its MOUNT or REW bit is on; p.126
    ll.1-5 and l.46 (KFAKE) clear SREW when the unit's CS comes in ready.
- **CHOSEN:**
  - **One REWIND entry, IOREW**, dispatching at run time. A unit in
    FIOTAB (a disk IOD) is rewound as before. A unit with no disk IOD goes
    to the loading deck's hook **FIOREW**, entered as IOREW was ($15 the
    R3a link, a1 the unit). A deck with a decimal tape points FIOREW at
    `iocs_tape`'s IOTREW; one without, at IOERR (`check_fortran_iocs_bin`
    keeps REWIND 99 failing loud that way). IOBFND's miss exit is IOERR
    for READ and WRITE and FIOREW for IOREW (a flag bit, IOBRWF).
  - **IOTREW**: find the unit in FIOREF; `$CHEX` first if this is the
    unit's first operation (p.23); then `$REW` and return. **No `$WAIT`:**
    MCP itself holds the unit's next operation until the rewind's CS
    (p.177 l.41), and p.45 reports the completion as CS, not EOP.
  - **SCAFFOLD, the rewind's CS.** The model's REWIND completes at once
    and sends no CS (`bsv/StretchIO.bsv`, the CONTROL notes). The bench
    readies unit 2 of channel 34 (`operatorReadyTape`: ready and CS) at
    the first arrival at IOTRW2, IOTREW's return from `$REW`. To lift it:
    the not-ready interval and the completion CS in `bsv/` (next, beside
    inter-record gaps and the UK retry).
  - **SCAFFOLD, the trap log.** The go job's stub logs 64 traps; this
    test lengthens PTRL to 160 in its own assembly only.
- **MEASURED** (`check_fortran_iocs_tape.py`): after sample 1 is read and
  its DATA line printed, `REWIND TAPE` and a second read of sample 1. MCP's
  calls are `CHEX RD RD RET WAIT`, then `RD RET WAIT` for each further
  record, then `REW`, a `$RET` from IOTOE's **signal** exit (word 4, the
  CS passed to the problem program), then 20 records again, each `RD
  RET WAIT`. The second read gives IDENT "SAMPLE NO. 1" and the 150
  observations bit for bit as the first.
- **Left (in order), revised:**
  1. FORM and the data cards through the system reader (`$SCR`). See
     "item 4, the system reader: findings" below.
  2. A LIM card instead of the SMAXUB plant. See "item 4, the LIM card:
     findings" below.
  3. In `bsv/`: inter-record gaps (so IOCS can ask for p.26's 17 words),
     the rewind's not-ready interval and CS, Fig. 4's UK retry.
  4. R3d item 3 step 3 (FIODSK on io_disk_image).

**R3d item 4, the LIM card: findings, 2026-12-03 (READINGS; not built).**
- C22-6678-1 p.13 (PDF 13, read in the ink) prints the deck of a job
  compiled by the FORTRAN chain: `JOB`, `TYPE, GO, FORTRAN, TITLE`,
  TITLE, `IOD` (if any), `REEL` (if any), `TYPE, GO, FORTRAN` (optional),
  `SUBTYPE, BIN`, the binary cards, the FORTRAN branch card, PROGRAM
  DATA. **There is no LIM card in it.** `LIM, A, B` is printed only for a
  job "to be executed" that does not need BSS's storage allocation (`TYPE,
  GO`, then `LIM, A, B`, then `IOD`).
- MCP listing, UNCODE (p.270 ll.48-49, p.271 ll.1-15, from the landed
  transcriptions): the card's first field is compared with the caller's
  disposition. YIO (p.385 ll.6-13) reads the IOD and REEL cards off TWS
  with disposition 4.0. A first field that does not match goes to YMKEAR;
  for 4.0 only a REEL card is then accepted (ll.11-15), anything else
  takes YUER, the error return (YIDCER). Disposition 2.0, the LIM card's,
  is given only at YC4B5 (p.384 ll.24-35), the card read "from source"
  after the TYPE card. For a GO,FORTRAN job that source is the PC area,
  stage 2 of `check_bss_mcp_go.py` (NOT RUN; SLRBU and SBAPP planted).
- So a LIM card on TWS can not reach YLIMC. MEASURED
  (`R3D4_TAMPER=limtws R3D4_STOP=YIDCER check_fortran_iocs_tape.py`: a
  `LIM,200000,214513` card ahead of the IOD card, SMAXUB not planted): the
  run stops at YIDCER (020454.00, the IOD-deck error) after 2,744,171
  cycles. SMAXUB stays 0, nothing is typed, and IOCS is never entered.
  The LIM card whose YLIMC writes SMAXUB (p.272 l.45) is the PC area's,
  the same card whose SLRBU and SBAPP the go job plants.
- To lift the plant: run stage 2 in the go job (YC4B5 → YRDFSO from the
  PC area on the disk → UNCODE 2.0 → YLIMC → YL1), with the PC area's
  LIM card CHOSEN as `LIM,200000,214513`. That changes the shared go job
  (`check_bss_mcp_go.py`, the HALTREPORT_ALL baseline). Left for a
  separate step. Whether SMAXUB survives from the processor phase to
  the GO phase's TMOVE is not traced.  **Done 2026-12-03 (third slice,
  below): it survives, and the plant is gone.**

**R3d item 4, stage 2 of the go job: readings and CHOSEN rules, 2026-12-03
(written before coding).**
- Read in the page images (C22-6728-1, printed page = PDF page):
  - p.65 (PDF 65), Compiler Control: compilers' "binary decks, LIM and
    IOD cards are in PROSA on the disk"; "When KSILO is initialized, JC4
    sets up $13 to cause the read source routine (YRDFSO) to transmit LIM
    and IOD cards from lower memory.  The bypass logic for I-O assignment
    is then entered at YC4B5."  Also: YLASTC goes "directly to YL1 for BSS
    jobs".
  - p.56 (PDF 56), Bypass I-O Assignment: "the LIM card is read at YC4B5.
    The read source routine is used because the flow is rejoined at this
    point for compiler LIM and IOD cards"; the limits go to YEDLL, SLRBU
    and SMARK; the IOD sequence "is skipped for jobs with no IOD cards.
    At the end SCORG is checked so that special action may be taken for
    compiler at YC4INT."
  - p.208 (PDF 208): "The LIM card and any IOD cards associated with
    chain are called in by MCP with the first link in the chain.  The
    limits become the upper and lower boundaries for the entire chain."
  - MCP listing (landed transcriptions): p.396 ll.24-27 ($13 = SJCTWS +
    15, count M, the source bit), p.387 ll.15-21 (YICDTM: 15 words from
    $13, count down 15; when the count reaches zero the card's first word
    is cleared, l.20, so the card after the area is no B card), p.384
    ll.24-56, p.270 ll.29-31 (UNCODE: column 1 must be B), p.271 ll.1-8
    (disposition 2.0 -> YLIMC), p.272 ll.19-48 (YLIMC; l.45 SMAXUB), p.385
    ll.1-13, p.392 ll.27-51 (YIDCER -> YBCERR -> no IODs -> WJC4G1), p.386
    l.7 (WJC4G1 -> YC4INT).
- **CHOSEN** (no held source prints the PC area's cards):
  - **PCBSS holds two cards:** the names card ` BSS` (as before) and the
    LIM card `B        LIM,200000,214513` (column 1 B, the statement from
    column 10, subfields split by the 0-3-8 punch, as the TYPE card).
    Its limits are the go job's CHOSEN limits, unchanged; no IOD card
    (BSS's own I/O is through $SPR).  So M = 30.
  - **The seam moves.** Stage 1a still stops at YC4B5; the stage 3-7
    bench now starts at YC4B5 with 1a's $13, the PC area as DISK FETCH
    left it in PP core (SJCTWS, 30 words) and 1a's KSILO, SCORG and YCIDBT
    words, and IBM's code runs YC4B5 -> YRDFSO -> UNCODE 2.0 -> YLIMC ->
    YL1 -> YIODSO -> YIO -> YIDCER -> YBCERR -> WJC4G1 -> YC4INT.  SLRBU,
    SBAPP (and SMAXUB, SMARK, YEDLL) are no longer planted.
  - KSILO+8..11 stay planted (BSS's input, check_bss_example4).

**R3d item 4, third slice: stage 2 of the go job, BUILT 2026-12-03**
(`tests/check_bss_mcp_go.py` STAGE 2, `tests/check_fortran_iocs_tape.py`).
SMAXUB is no longer planted: IBM's YLIMC writes it from the PC area's LIM
card, and TMOVE takes CHITRAN's tape IOD with it.  MEASURED:
- **The path is as read.** Stages 3-8 of the go job pass on it. At WJC4G's
  $RET: SLRBU = 200000 at .32, 214513 at .0, bit .57 on; YEDLL = 200000;
  YEDLL+1 = 15.0; SMAXUB = SMCP (214514.00), the same at the stop.
- **The plant had SBAPP wrong.** p.384 ll.41-44 (KCI,14,YMAX / BXH,$+1.0
  / LCI,14,YMAX) keep B when it is above YMAX. C22-6728-1 p.56 says JC4
  "makes sure it is greater than YMAX". So SBAPP = 214513, not the plant's
  30000. Consequences:
  - Resume load's PP clear in stage 3 (p.332 ll.12-17) now reaches 214513,
    which adds about 1.4M cycles (stage 7 at ZJOBC1: 3,462,272 ->
    4,869,430). Stage 8's step cap goes 4.5M -> 6M.
  - The clear erases anything planted in PP core before stage 3. The tape
    test's IOCS (SCAFFOLD at 150000) is now parked outside PP memory. The
    go job's stub moves it into place as it enters the BSS processor
    (`G.INSTALL`). MEASURED without the move: no MCP call, 9 FAIL.
- **IBM's diagnostics run.** A blank second PC card (nolim), or the old
  limits `LIM,200000,214777` (lim, upper above SMCP: p.272 ll.40-41), is
  refused. MCP prints "LIM CARD ERROR - JOB REJECTED." and the job is
  skipped; 48 identical FAILs each.
- Injections, all OBSERVED and recorded in the two tests' headers: nolim,
  lim, ylimc45 (l.45 a NOP: only the SMAXUB check fails), and the tape
  test's smaxub (now ylimc45 there: 11 FAIL).
- **Left (in order), revised:**
  1. FORM and the data cards through the system reader (`$SCR`). See
     "item 4, the system reader" below.
  2. In `bsv/`: inter-record gaps, the rewind's not-ready interval and CS,
     Fig. 4's UK retry.
  3. R3d item 3 step 3 (FIODSK on io_disk_image).

**R3d item 4, the system reader: findings, 2026-12-03 (READINGS; not built).**
- C22-6678-1 p.13, note 3: "The reading of program data which follows
  the branch card must be initiated by the problem program". So FORM and
  the control cards are in the system input after the FORTRAN branch
  card, and IOCS reads them with `$SCR` (p.19-20: FWA, N, M, then `B,END`
  and the normal return; 15 words a card).
- In MCP, `$SCR` (68.32) goes through MIFTTT to the spooler's VVSCR
  (p.121 l.14, "68.32 SPOOL CARD RESD"), served at VSCR (p.222 ll.13-31).
  That gives cards from the input queue, which the spooler fills from
  the reader on its CS (stage 8 of the go job runs that path for job 2's
  JOB and TYPE cards: p.215 l.40, p.216 l.51, p.222 l.31).
- Not yet in this test: the go job's JOB and TYPE cards come from a `$SCR`
  stub (stage 1) and its binary cards from TWS, so the job's input stream
  has never gone through the spooler. Three things are needed:
  - the reader image holding CHITRAN's data cards behind the job's own;
  - the operator's CS for them;
  - IOCS's system-reader FIOGET (`$SCR`, then a Hollerith-to-A8 table for
    the 12-bit columns).
- Reader capacity: CHITRAN reads 6 cards before sample 1's tape read:
  FORM, the control card, POOLID, the pool card (NOINTP = 1, one card),
  and BOTH samples' control cards, since the `DO 200 I=1,NOJOBS` loop
  (lines 41-45; NOJOBS is NOSAM = 2 by EQUIVALENCE, line 17) reads every
  sample's card before CHI is first called (lines 22, 25, 37, 39, 43
  twice). That is 90 words (corrected 2026-12-03 from "5 cards, 75
  words"); the model's reader holds 32
  (`DeviceWords`). So the reader must be reloaded by further OPERATOR
  ACTIONs, or the reader image enlarged in `bsv/`. FORM and the control
  card alone (30 words) fit, but NOBS stays planted then.
- **MEASURED 2026-12-03 (`R3D4_SCRPROBE=1 check_fortran_iocs_tape.py`, a
  diagnosis knob; R3D4_PCLOG=1 for the path): STOPPED, B is not built.**
  The probe:
  - loads FORM and the control card into the reader (30 words);
  - the operator readies the reader (CS on channel 32) when the PP reaches
    IOCS's first word;
  - the driver then gives a raw `$SCR` of two cards (C22-6678-1 pp.19-20:
    FWA, N = 2, M, `B,END`).

  What happens:
  - On the CS, MCP's spooler reads the reader: reports 32:00001, then
    32:00110 (EE with EOP, the 32-word image used up), as in the go job's
    stage 8.
  - It then runs the card scan VSCAN (MCP listing p.217 ll.7-39): the
    column-1 test at VSC7 (l.14), then VSC3's step of 15 words.
    VSC0/RSWITC's test against RJOB and RCOMD (ll.4-5, 21-28) is never
    reached, because neither card has the B punch in column 1. So both
    cards are skipped as cards that belong to no job.
  - The PP's `$SCR` goes through SIFAE to VSCR (p.222 l.13) -> VSCRA ->
    VREQ, which queues the request.
  - The spooler then waits for reader I/O: VRDQ -> VACTX -> p.224 ll.16-17
    `B,DMCP / ,DRIO`, PC at 224527.
  - Neither the end return nor the normal return is given (SCRF 0, M 0)
    in 435,000 steps; the run ends at the step cap. Nothing is typed.

  Why: the input program is still where IPL left it, scanning for a JOB or
  COMD card. JC4's first-card request (SSCR4) at ZJOBC1 is the post-IPL
  state. This job's JOB and TYPE cards never went through it: stage 1's
  `$SCR` is a stub. A data card is honoured only inside a job the input
  program has started, so planting the spooler's state would only replace
  one plant with another.

  **To lift (in order):**
  1. Stage 1 of the go job from the reader. JOB and TYPE through the
     spooler, as stage 8 does for job 2: JC4 from ZJOBC1, SSCR4, then YTCSR's
     `$SCR`. This replaces the stage-1 `$SCR` stub.
  2. Room for the cards behind them. JOB + TYPE + FORM + the control card
     is 60 words; the model's reader holds 32 (`DeviceWords`). Either:
     - a second operator load mid-run (gen_tb: `loadReaderWord` /
       `setReaderPos` exist in StretchIO; no bsv/ change), or
     - a larger reader image in bsv/.
  3. Then IOCS's system-reader FIOGET: `$SCR` and a Hollerith-to-A8 table.
     Its oracle is the FORM record equal to today's planted words, and TAPE
     = 5 from the control card under FORMAT 100.

  NOBS stays planted throughout, since it comes from READ(10), the disk.

**R3d item 4, the system reader, step 1: CHOSEN rules, 2026-12-04
(written before the first run).**
- Read: C22-6678-1 printed p.7 (PDF 7, in the ink): "One JOB card and one
  TYPE card must be at the beginning of every problem program in that
  order"; the JOB card is `B JOB, any identification`.  MCP listing p.391
  ll.37-42 (ZJOBC1: SIC,SPRIMR / BD,SPRIME / ,SJC4 / BE,$+.32 / B,DMCP /
  ,SDRET, JC4 primed and MCP's $RET), p.381 ll.44-56 and p.382 ll.1-3
  (JC4 again: RNOREJ's `,SSCR4`, the first card request, MIFTTT 79.0),
  p.217 ll.7-39 (VSCAN, the column-1 B test and the JOB/COMD compare).
- **CHOSEN:**
  - **The stage-1 bench starts where the post-IPL bench stopped:** at
    ZJOBC1 (020416.40), with $IA, the boundaries and the mask as the
    post-IPL image's words 2, 3 and 12 hold them (asserted).  The other
    registers are not restored: ZJOBC1's next act is MCP's $RET, and the
    dispatcher sets JC4's registers when it unprimes it.
  - **The deck in the reader:** the JOB card `B        JOB,EXAMPLE4`
    (the name CHOSEN: the job is C28-6379's Example 4) and the case's TYPE
    card, laid out as the TYPE card was (column 1 B, the statement from
    column 10, 0-3-8 separators).  30 of the reader's 32 words.
  - **OPERATOR ACTION, the reader readied at ZJOBC1:** the operator loads
    the deck and readies the reader (CS on channel 32) when job control
    first waits for a job card, the bench's first instruction.  This is
    stage 8's action for job 2, the same wait.
  - **The stage-1 stub becomes an observer only.** SIT+21's BD goes to a
    hook that logs each trap's STIC (TLOG) and snaps the words at the first
    four `$SCR`/`$FETCH` calls. Then it gives every trap, `$SCR` included,
    to MCP's SIFAE at l.7.  The `$SCR` stub (M-b) is deleted.
  - **The three cases share one bench:** each case's deck is read from a
    hex file (gen_tb `reader_deck`, a RegFile like the image's
    `fast_load`), so the bench text is the same for all three.
  - Stages 3-7 still start at YC4B5 from the post-IPL image, with stage
    1a's KSILO, SCORG, YCIDBT, $13 and PC area copied in.  So the spooler
    state that stage 1 leaves (a job started) does NOT reach the GO
    phase yet.  It is the next step, and IOCS's `$SCR` needs it.

**R3d item 4, the system reader, step 1: BUILT 2026-12-04**
(`tests/check_bss_mcp_go.py` STAGE 1; `tests/gen_tb.py` `reader_deck`).
MEASURED:
- **The premise holds (probe, not kept as a check).** Stage 8 with the
  deck `JOB,SECOND` plus CHITRAN's FORM card: YTCSR's `$SCR` returned the
  FORM card into YBCBU, bit for bit.  So once the input program has taken
  a JOB card, a card with no B punch is queued and handed to `$SCR`.  (The
  job is then rejected, since the card is no TYPE card.)
- **Stage 1 runs from the reader.** In all three cases the 18 traps from
  the reader's CS to YTCSR's card in hand are stage 8's (JOB2_TRAPS[:18]).
  The reader reports 32:00001 and then 32:00110, and "EXAMPLE4 00:00:00"
  is typed.  YBCBU holds the reader's TYPE card.
- **Every stage-1 check passed unchanged,** and so did stages 2-8 and the
  tape test.  1a now takes 191,490 cycles (98,338 from the stub).
- **1c ends differently.** The failed PCFORTRA fetch now rejects a real
  job: YTCERR -> YBRLOG -> WRESTR (p.386 ll.37-55, $RET from 020232.40).
  The `$EOJ` path then asks for the next card, and the spooler types
  SERVICE THE CARD READER.  (With the stub, MCP idled in KFRONT.)
- **Injections (OBSERVED, in the test's header):**
  - job1nocs: 35 FAIL.
  - job1jox: 29 FAIL.
  - job1typego: 13 FAIL, all of them 1a's.

**R3d item 4, the system reader, steps 2-3: CHOSEN rules, 2026-12-04
(written before coding).**
- Read: C22-6751 p.13, "DATA INPUT TO THE OBJECT PROGRAM": a READ with
  no unit reads the system input, one card a record.  C22-6678-1 p.13 note
  3 (the problem program reads the data after the branch card); pp.19-20
  ($SCR: FWA, N, M, `B,END`, then the normal return); printed p.56,
  Appendix F (the punches).  MCP listing p.384 ll.6-11 (YTCSR's `$SCR`:
  ,YBCBU / ,1.0 / ,0 / B,YC4B); p.216 l.24 ("SERVICE THE CARD READER")
  and p.224 ll.16-17 (the spooler's B,DMCP / ,DRIO wait at 224526.00).
- **CHOSEN:**
  - **The seam (step 2):** in `check_fortran_iocs_tape.py` the stage 3-7
    bench starts at ZJOBC1 with the job's whole deck in the reader
    (`check_bss_mcp_go.FROM_READER`).  JC4 runs stages 1-2 again in that
    bench, so the GO phase runs in the job MCP's input program started.
    Nothing of stage 1 is copied.  The go job's own stage 3-7 bench is
    unchanged.  Moving it too would change its fetch log and counts and
    stage 8's two-deck reader, and is left as a separate step.
  - **The deck:** `B JOB,CHITRAN`, `B TYPE,GO,FORTRAN`, then CHITRAN's
    first two data cards, FORM `(8F10.0)` and the control card (`    2
    5    1    2    1    2`).  That is 60 words.  The IOD and REEL cards
    and the binary deck stay on TWS (SCAFFOLD, as before).
  - **OPERATOR ACTION, the reader refilled (step 2):** the reader holds 32
    words, so the first 30 (JOB and TYPE) are loaded before the run.  The
    next 30 (FORM and the control card) go in by `gen_tb` `reader_deck`'s
    refill at the first arrival at 224526.00, the spooler's wait for the
    reader after it typed SERVICE THE CARD READER.  The source is that
    printed message: the operator puts the next cards in the hopper and
    readies the reader (CS).
  - **IOCS's system reader, IOSGET (step 3, `iocs_scr.strap`):** for unit
    0 it gives `$SCR` of one card (N = 1.0, M = 0, as YTCSR).  For any
    other unit it goes to the deck's FIOGTT (B,IOTGET).  The end return
    fails loud (IOERR).  Columns become A8 through IOSTAB, one word for
    each Appendix F character that has punches: the 12-bit column in
    bits 0-11, the A8 code (strap2/a8.py) in bits 16-23.  The table is
    generated from cards.py and a8.py and checked against them.  `;`
    (punches 11-0) has a8.py's CHOSEN 0o035.
  - **The replayed statements:** CHITRAN's main lines 22 and 25, `READ
    400,FORM` (FORMAT(10A8)) and `READ 100,NOSAM,TAPE,GROUP,NOTRAN,
    (IT(I),I=1,NOTRAN)` (FORMAT(16I5)).  The tape reads then use the TAPE
    read here.  NOBS stays planted (READ(10), the disk).

*(Superseded 2026-12-04: see "steps 2-3 with per-unit reels: DONE"
below; this block is the record of the first measurement.)*

**R3d item 4, the system reader, step 2: MEASURED 2026-12-04, BLOCKED
(not committed as a check).**  The tape test was run with the seam above:
FROM_READER, the deck JOB `CHITRAN` / TYPE / FORM / control card, the
refill at 224526.00, and IOSGET as FIOGET.  The diagnostic edits are not
kept.
- The job starts as in the go job's stage 1: the reader is read
  (32:00001, 32:00110), and "CHITRAN 00:00:00" is typed.  JC4 runs stages
  1-2 in the bench (SMAXUB = SMCP again).
- **It stops at the stub's BADOP (STOPC 4) after 4,209,149 cycles, while
  the BSS processor runs (stage 4):**
  - STIC is 222266.00, p.204 l.9's `,$W` in the print program's output
    subroutine CAOS3A (BADOPX: op 1.32, $W).
  - The cause: the JOB card's path puts the job's own lines into the
    print buffer (p.382 ll.28-31 and 54-56, ZSPLPR: the JOB card and the
    time and date; p.201 ARET1).  So BSS's twelve `$SPR` lines (p.17's
    map) overflow the 12-line record (CNUM 12, p.209 l.49).  The print
    program writes buffer X to the OUTPT reel during the BSS processor's
    run.
  - In the go job's old seam the buffer starts empty, and the twelfth
    line leaves the record waiting for the output EOJ (stage 4).
- Why that is a blocker and not a pin to move:
  - The stage-4 stub (STUB1, SCAFFOLD) serves only the BSS processor's
    `$SPR`, `$EOJ` and `$RET`.  A real `$W` from MCP's print program
    under it would need MCP's I/O path under the stub's ITAB and mask.
  - OUTPT is channel 34 unit 0. Its MOUNT bit is on, so K NO GO would hold
    the `$W` (as in stage 7) until an operator readies unit 0.
  - **The model has one reel for every tape unit** (StretchIO, "NOT
    MODELLED: the units' DATA").  So readying OUTPT would make MCP read a
    label from, and write the listing onto, tape 4156's reel.  The bench
    readies unit 2 at the FIRST arrival at KCHOPN, which would now be the
    OUTPT hold.
- **Ways forward (owner or a later step to choose):**
  1. Per-unit reel data in `bsv/` (StretchIO), so OUTPT and tape 4156 are
     two reels.  Then let the stage-4 stub pass MCP-level traps (STIC in
     MCP's area) to SIFAE, and ready OUTPT as stage 7 does.
  2. Or run CHITRAN as the deck C22-6678-1 p.13 prints for an
     already-compiled job, `TYPE,GO` with LIM, IOD and REEL cards and the
     binary deck in the reader.  There is no BSS processor run (no stage
     4), and MCP's resume load reads the deck through `$SCR`.  That needs
     the binary deck as reader cards and several refills.
- What step 2 built and kept:
  - `gen_tb` `reader_deck` refills: copy one word a clock, then
    `setReaderPos(0)` and the CS in a rule more urgent than `run`.
    setReaderPos and operatorSignal conflict with getPC and halted inside
    one rule (bsc G0004, measured), so they need their own rule.
    **Probe (measurement, not a suite check):** stage 8's bench with
    `JOB,SECOND` and `TYPE,GO` loaded first and `LIM,200000,214512` plus a
    blank card as the refill, at the first arrival at 224526.00.  The
    operator actions came at ZJOBC1 and then at 152236 (224526.00, step
    5,005,624), after SERVICE THE CARD READER was typed.  The reader
    reported 32:00001, 32:00110 twice, and SLRBU's B field ended
    214512: the refilled LIM card went through YLIMC and YL1.
  - `check_bss_mcp_go.FROM_READER`: the option stays; with it the SIT
    markers are not planted and SYSMOD is read from the image.
  - `iocs_scr.strap` (step 3): assembled in the tape test; IOSTAB is
    checked word for word against cards.py and a8.py; entered since
    2026-12-04 (below, "steps 2-3 with per-unit reels: DONE").

**OWNER DECISIONS, 2026-12-04 (recorded as given):**
- **Per-unit reels** (way forward 1 above), not CHITRAN as a precompiled
  `TYPE,GO` job (way forward 2 is ruled out).
- **`REEL,PUL04156` is kept** (the CHOSEN reel number of the first slice;
  p.46 prints `REEL,PUL`).
- **STRAP II: P = message 31.**

**Per-unit reels: BUILT 2026-12-04** (`bsv/StretchIO.bsv` "THE REELS",
`bsv/StretchTapeSourceFile.bsv`, `bsv/host_tape.c`; checked by
`tests/check_tape_reels.py` on `decks/host_tape/io_tape_reels.strap`).  Reference
Manual printed p.120 (PDF 123): after LOCATE "all operations giving this
channel address refer to the same device"; printed p.133 (PDF 136, read in
the ink 2026-12-04): up to eight units on one tape control.  Every tape
method acts on the selected unit's reel.  In a host build unit u has its
own reel and position when `$STRETCH_TAPE_<u>` names a file; every other
unit shares the common reel `$STRETCH_TAPE` and its one position, as
before, so a bench that names no own reel is unchanged.  The vector build
keeps one reel.  `check_bss_mcp_go.run_bench(reels={unit: path})` mounts
them; an own reel's writes are `got["_tapeu"]`.

**R3d item 4, the system reader, steps 2-3 with per-unit reels: DONE
2026-12-04** (`check_fortran_iocs_tape.py`, now its default; the old seam
is `R3D4_READER=0`).  CHITRAN's `READ 400,FORM` and `READ 100,NOSAM,TAPE,
GROUP,NOTRAN,(IT(I),I=1,NOTRAN)` are read from the system reader through
MCP's `$SCR` (iocs_scr.strap's IOSGET as FIOGET), in a job MCP's own input
program started.  The seam as CHOSEN above (deck JOB `CHITRAN` / TYPE /
FORM / control card, the refill at 224526.00), plus:
- OUTPT is the common reel, a blank one of `REEL_WORDS` zero words (as
  stage 7); tape 4156 is unit 2's own reel (`reels={2: ...}`).
- OPERATOR ACTIONS: the reader at ZJOBC1; unit 0 (OUTPT) at the first
  arrival at KCHOPN; the reader refilled at 224526.00; unit 2 (tape 4156)
  at the second arrival at KCHOPN (gen_tb's nth-arrival action,
  `R3D4_KCH`).
- Under `FROM_READER` the stage-4 stub (SCAFFOLD) passes a call it does not
  serve to MCP's SIFAE (l.7) when STIC is at or above SMCP (214514.00); its
  interruption table takes indicators 9-13 (EPGK UK EE EOP CS) to SIT's own
  entries, as IPL left them; and a `$RET` returns to the BSS processor
  (IRETP) only from ARET1 (p.201 l.54, 222146.40), the print program's own
  end -- every other `$RET` from MCP's code goes to SIFAE.
MEASURED (the stop each fix moved):
- Without the `$RET` rule (`R3D4_TAMPER=earlyret`): the print program's
  `$W` (from 222266.00, p.204 l.9) is held (OUTPT's MOUNT bit), MCP waits
  at KCHOPN, the operator readies unit 0, the CS is taken; then a `$RET`
  of the print code after the hold (stage 7's AFTER_W, p.209 ll.44-48,
  222572.40 / 222574.40; the last trap's STIC was 222574.40) went to
  IRETP, the stub resumed the BSS
  processor early (NRET = NSPR = 11 at the stop: the stub counts a $SPR on entry, so the
  `$W` came inside the eleventh, not the twelfth as read above; that line not
  done) and it took Address Invalid (indicator 16): STOPC 3 at 222574.40
  after 4,214,190 cycles, no tape word written.  The earlier INFERRED
  reading (MCP's return routine needed, M-b) was wrong: the stub's own
  return rule was.
- With it: the run reaches IOCS's TDONE (half-word 106497) after 7,994,687
  cycles.  NSPR = NRET = 12; OUTPT (the common reel) gets 152 words from
  the load point: a label, a tape mark, one 150-word print record; nothing
  is written on tape 4156; the console types `CHITRAN 00:00:00`, the SET UP
  / MOUNT REEL 04156 ON CHANNEL 34 UNIT 2 lines and SERVICE THE CARD
  READER.  Two `$SCR`s precede MCP's tape path; FORM is `(8F10.0)`, the
  control card gives NOSAM 2, TAPE 5, GROUP 1, NOTRAN 2, IT 1 2; every
  earlier check (IDENT, 150 observations, the DATA check's MEAN and SD,
  REWIND and the re-read) passes on the values read.
- NOBS stays planted (it is not among READ 400's or READ 100's items).
- Injections, OBSERVED: `onereel` (the model before per-unit reels:
  OUTPT and tape 4156 one reel) 7 FAIL, the print record is written over
  tape 4156's first records and FLIBER is reached; `nositio` (no SIT
  entries in the stub's table) 17 FAIL, the CS taken by the stub's BADI at
  222265.40; `earlyret` 17 FAIL (the same set), the stop above.

**R3d item 4, the system reader, step 4: ALL of CHITRAN's cards through
`$SCR`. CHOSEN rules, 2026-12-04 (written before coding).**
- Read (`decks/fortran/ad0646577_chitran.cards`, the main's deck lines;
  ink-verified transcription): line 25 READ 100,NOSAM,TAPE,GROUP,NOTRAN,
  (IT(I),I=1,NOTRAN); lines 29 GROUP=GROUP+1, 30 IF(GROUP.GT.1.AND.
  NOSAM.EQ.1)GROUP=1, 35 IF(GROUP.EQ.1)GO TO 201; line 37 READ 400,POOLID;
  line 39 READ 101,INTOVP,NOINTP,(INTERP(L),L=1,NOINTP) under line 40's
  FORMAT(5X,15I5/((16I5))); lines 41-45, the DO 200 loop over NOJOBS
  (EQUIVALENCE(NOSAM,NOJOBS), line 17): line 43 READ 100,NOBS,INTOV,NOINT,
  (INTER(L),L=1,NOINT), line 44 NOBSA(I)=NOBS, line 45 WRITE(10) of the
  same items.  CHI then reads them back after its REWIND 10 (line 108):
  line 116 READ(10)NOBS,INTOV,NOINT,(INTER(I),I=1,NOINT), and line 120's
  tape read takes NOBS observations.
- **So NOBS is carried by sample 1's control card** (the data's card 5,
  `  150    5    2   20   25`), line 43; the disk only carries it from the
  main to CHI.  The "NOBS stays planted, since it comes from READ(10)"
  above named only the last leg.
- **CHOSEN:**
  - **The deck:** JOB, TYPE, then all six data cards in their order (FORM,
    the control card, POOLID, the pool card, sample 1's and sample 2's
    control cards): 8 cards, 120 words.
  - **OPERATOR ACTIONS, three refills, not a larger reader.**  No held
    source sizes the model's reader image, and the 7030 reader is fed
    from a hopper the operator fills; MCP's own message SERVICE THE CARD
    READER (p.216 l.24) asks for exactly that.  The reader is left at
    32 words (`DeviceWords`, bsv/ unchanged) and refilled with two cards
    at each of the first three arrivals at the spooler's wait, 224526.00
    (deck words 30-59, 60-89, 90-119).  To be MEASURED, not assumed: that
    each refill comes after the previous load's EE/EOP report and that
    SERVICE THE CARD READER is typed before each.
  - **The replay:** lines 22 and 25 as before; then lines 29, 30 and 35 on
    the values read (GROUP+1 = 1, or NOSAM = 1, skips the pool cards);
    lines 37 and 39; the DO 200 loop for I = 1..NOSAM, each card into
    its own sample's NOBS, INTOV, NOINT, INTER (as
    `check_fortran_iocs_in.py`) and NOBSA(I).  Lines 27, 28 and 31-34
    (IPRINT = 1; GROUP > 3: STOP; the IPRINT = 2 branch) are not replayed;
    the read values do not take them (the control card's check pins
    GROUP = 1, NOSAM = 2).
  - **SCAFFOLD, the unit-10 leg:** this job's FIOTAB holds no disk IOD
    (R3d item 3 step 3 puts 12B and 10B on the model's disk), so line 45's
    WRITE(10) and line 116's READ(10) are not replayed.  CHI's NOBS is
    sample 1's, as read from its card at line 43: the round trip would
    give back what was written.  Without per-sample words NOBS would be
    sample 2's 125 after the loop.

**R3d item 4, the system reader, step 4: DONE 2026-12-04**
(`tests/check_fortran_iocs_tape.py`).  All six of CHITRAN's data cards
come through MCP's `$SCR` (IOSGET): FORM, the control card, POOLID, the
pool card, sample 1's and sample 2's control cards.  MEASURED:
- **Three refills, not a larger reader (as CHOSEN).**  The reader reports
  32:00001 and 32:00110 four times; the operator actions come at ZJOBC1
  (step 101), KCHOPN unit 0 (4,213,246), 224526.00 three times
  (5,183,628, 5,851,997, 6,458,447), KCHOPN unit 2 (7,108,415) and IOTRW2
  (8,213,588); SERVICE THE CARD READER is typed three times, so every
  refill answers MCP's own request.  Each refill comes after the previous
  load's EE/EOP report; none dropped a card (all six cards' values check).
- **Six `$SCR`s before `$CHEX`;** READ 101 stops before its `/` (INTERP(2)
  untouched, no seventh card).
- **Values read:** POOLID card 3 in A8; INTOVP 5, NOINTP 1, INTERP(1) 40;
  sample 1: NOBS 150, INTOV 5, NOINT 2, INTER 20 25; sample 2: 125, 5, 1,
  15; NOBSA = 150, 125; the tape reads take NOBS = 150.  Every earlier
  check (IDENT, 150 observations, MEAN/SD, REWIND, the re-read, TDONE)
  passes on them.
- **Cycles:** TDONE after 9,260,305 (7,994,687 before): +1,265,618, the
  four more `$SCR`s and the spooler's two more refills and reads.  The
  trap log (this test's assembly) was full at 160 traps and is now 200.
- **Nothing a card carries is planted.**  Left SCAFFOLD: the unit-10 leg
  (line 45's WRITE(10), line 116's READ(10)) until R3d item 3 step 3.
- Injections, OBSERVED (the test's header): swapsamp 6 FAIL (NOBS = 125),
  norefill3 15 FAIL (the fifth `$SCR` waits at 224527.00 to the step
  cap), poolcards 2 FAIL (POOLID and READ 101, as predicted), ptrl160 1
  FAIL (the trap-log check), mcpop 23 FAIL (below); onereel 7, nositio 23 and earlyret 23
  re-run on step 4.

**The stage-4 stub's FROM_READER rules, 2026-12-04**
(`tests/check_bss_mcp_go.py`):
- **IRETP's address is derived, not written in.**  The rule took a `$RET`
  to the BSS processor only from STIC = 222146.40, a literal.  It is now
  IBM's symbol ARET1 (p.201 l.53, the image's symbol table) + .32, the
  half-word of l.54's `,$RET`; the bench asserts that the image's word at
  ARET1 is what p.201's !CHECK lines print (`000040.10 00` B,$MCP,
  `000041.00 80` ,$RET).  The generated words are unchanged (the same
  value), so the go job's own runs are untouched.
- **New injection for "an unserved operation from MCP's code (STIC >=
  SMCP) goes to SIFAE":** `READER_OP_TO_SIFAE` False (tape test
  `R3D4_TAMPER=mcpop`) sends it to BADOP.  OBSERVED: 23 FAIL, STOPC 4 at
  STIC 222266.00, BADOPX op 1.32 ($W, p.204 l.9) after 4,212,339 cycles:
  exactly the BLOCKED stop recorded in "step 2: MEASURED" above.

**CHITRAN test 4's FREQ_DIFFER (4 of 40 cells): investigation, 2026-12-04
(not fixed; FREQ_DIFFER stays pinned in `check_fortran_iocs_bin.py`).**
- Where the edges are (exact rational arithmetic, host): in test 4 the
  pooled observations are deviations from each sample's mean (CHI lines
  131 and 134-140), MIN and MAX are sample 1's (MINP, MAXP: 5.7 - mean1 and 24.7 -
  mean1), so RANGE = 19 and DELTA = 0.475 exactly, and JJ = (OBSERV-MIN)/
  DELTA (line 196) is an EXACT integer for every sample-1 observation x
  with x - 5.7 a multiple of 0.475: 5.7, 7.6, 9.5, 11.4, 13.3, 15.2, 17.1,
  22.8, 24.7.  Such an observation's bin is decided by the last bit of the
  floating-point arithmetic.
- **Exact arithmetic gives the model's counts:** rows 12/13 = 10/16 and
  36/37 = 2/3, as FREQ_DIFFER pins.  The 7030 printed 12/14 and 3/2: the
  two observations 11.4 (JJ = 12) and the one 22.8 (JJ = 36) fell one bin
  LOW on the 7030, and the other seven edge values did not.
- **A host simulation of 48-bit normalized floating point**
  (`tests/study_chitran_bin_edges.py`, host only, not in the suite: each decimal input converted to 48 bits either
  truncated or to nearest; each +, -, / truncated or to nearest; the
  sample means summed in order, CHI lines 126-128) gives, for test 4:
  - input truncated, arithmetic truncated: no observation off its exact
    bin (the model's counts);
  - **input to nearest, arithmetic truncated: exactly 11.4 (twice) and
    22.8 one bin low, i.e. the 7030's printed counts in all 40 cells;**
  - input truncated, arithmetic to nearest: 13.3 and 17.1 low (wrong);
  - both to nearest: seven values low (wrong).
- **The same holds for tests 1-3** (sample 1, 20 intervals, DELTA = 0.95):
  exact and truncated/truncated arithmetic differ from the printed column
  in rows 6-7 and 18-19 (10/18 printed, 8/20 computed; 3/2 printed, 2/3
  computed); input to nearest with truncated arithmetic reproduces all
  20 printed cells.  Test 3 (sample 2, 15 intervals) has no edge value
  and every variant matches.  Test 2 (25 intervals) matches under
  exact, truncated/truncated and nearest/truncated alike; tests 5-8 (LN X) need ALOG's last bits and were
  not simulated.
- **INFERENCE (not checked on the model):** the 7030 run's decimal input
  conversion (IBM's IOCS F conversion, lost) produced, for these values,
  the binary number nearest the decimal (or at least one not below it),
  while the arithmetic truncated (an ASSUMPTION of the simulation, about
  the 7030 and about the model alike: neither was measured for this
  note, and the Reference Manual's rule was not re-read).  The model's counts match exact arithmetic, which
  points at our iocs_in.strap F conversion giving a value at or below the
  decimal (it converts by exact powers of ten, CHOSEN).  So the likely
  cause is the reconstructed input conversion, not the model's floating
  point or the CHOSEN reading of JJ.
- **To settle it (left):** dump the model's words for 11.4, 22.8 and
  15.2 after iocs_in's F conversion and compare with the truncated and the
  nearest 48-bit values; if iocs_in truncates, a rounding F conversion is
  a library change whose oracle is tests 1 and 4's printed columns (60
  cells) -- to be written down as CHOSEN before coding.

**R3d item 5: what C22-6751 asks of IOCS beyond CHITRAN, 2026-12-24.** Pages
10-14 and 24-27 read again in the ink, against what items 1-4 built. All of it
runs on the emulator; **none of it has been run on the Bluespec model**, and
nothing below but READ and REWIND of a decimal tape and `$SCR` has run under
MCP.

| asked by | what | who uses it in decks/fortran/ | state |
|---|---|---|---|
| p.12 | the scale factor P | NECKLACE (1P8E14.6, 1P2E14.6) | BUILT, E and F output; on input it fails loud (p.12 defines it by the printed number only; no deck reads under one) |
| p.13 | a blank numeric field | BI-CHI, Kolmogorov, NECKLACE | BUILT, with a switch: see the finding |
| not in the manual | `$text$` in a FORMAT | HOTFLO | BUILT, output only |
| pp.14, 27 | the unit chosen at run time; pseudo-IODs $READER, $PUNCH, $PRINTER | all five decks | BUILT, `iocs_unit.strap` |
| pp.13, 24 | PRINT f to `$SPR` | all five | BUILT |
| pp.13, 24 | PUNCH f to `$SPU` | none | BUILT |
| pp.14, 26 | WRITE (u,f) on decimal tape | HOTFLO's WRITE(12,18) | BUILT, `iocs_tape.strap` |
| pp.14, 27 | END FILE, BACKSPACE, decimal tape and disk | none | BUILT, `iocs_tape`, `iocs_bin` |
| p.23 | the closing-out of files last written | every deck's end | BUILT, `iocs_tape` IOTCLS |
| pp.14, 25 | binary READ and WRITE on magnetic TAPE, "automatically blocked" | none | NOT BUILT |
| p.27 Fig. 10 | the non-system printer | none | NOT BUILT, fails loud |
| p.25 | a TAPE IOD with no B or D, its kind settled by the first operation | none | NOT BUILT |
| p.13 | I input "modulo 2**38" | none | fails loud past 2**38 |
| p.26 | FIODSK on the model's disk through `$CHEX` | CHITRAN | open, item 3 step 3 |

- **THE RULES, CHOSEN:**
  - a2 of a formatted statement: 0 READ f and PRINT f, 1.0 PUNCH f, else the
    unit's address.
  - FIOPSD, the deck's table of pseudo-IODs (`iocs_unit.strap`'s header).
  - A tape record: the FORTRAN record from its first character, as written, in
    six-bit frames, blanks to the end of a whole word.
  - BACKSPACE at the start of a file or tape fails loud. A mark counts as a
    record. READing a mark fails loud: the language has no test for it.
  - Closing out a decimal tape is one tape mark (`$WEF`).
- **OPEN:** p.26 says a decimal record is "from 1 to 17 words in length". 133
  six-bit frames are 13 words; 17 words hold 133 eight-bit bytes. Either p.26
  counts the line before it is packed, or IBM's IOCS packed otherwise.
- **HOOKS** a loading deck must now define besides the old ones: FIOEFL,
  FIOBSP (with `iocs_bin`), FIOEOF (with `iocs_scr`), FIOPSD (with
  `iocs_unit`), FIOCLS (with `stop`). `check_fortran_iocs_bin.py` and
  `check_fortran_iocs_tape.py` define theirs.
  **`check_fortran_iocs_tape.py` has only been ASSEMBLED since** (with each of
  its tampers); it needs the MCP bench, which the emulator has not. It must be
  re-run on the Bluespec model.
- **CHECKED BY** `check_fortran_iocs_forms.py` (every record NECKLACE, BI-CHI
  and Kolmogorov printed but the pinned few that no FORMAT of theirs writes:
  843 written back, 74 read and printed), `check_fortran_iocs_units.py`
  (a SCAFFOLD MCP) and the new unit 16 of `check_fortran_iocs_bin.py`.

**Findings from the printed records, 2026-12-24.**
1. **CHITRAN's test 4 is settled: the input conversion rounds.** The proposal
   above ("To settle it") was carried out: `iocs_in.strap` now rounds its last
   division to the nearest word (DIVIDE DOUBLE's 49-bit quotient, STORE
   ROUNDED). The pooled FREQUENCY column of test 4, counted by the program
   itself, is then as printed in 40 of 40 cells, where it was 36, and all 275
   observations are the word nearest the punched decimal, where 163 were. FREQ_
   DIFFER is empty. So the "fingerprint of 7030 floating point" was IOCS's
   rounding. CHOSEN still: the 7030's IOCS may have rounded some other way that
   gives these cells. Tests 1-3's columns were not run in this form.
2. **A blank E or F field is a minus zero at NWL and a plus zero at LASL.**
   BI-CHI and Kolmogorov (1967-68) echo `-.00000000E 00` and `-.000000`;
   NECKLACE echoes `.000000E 00` for five blank fields of card 7, and prints
   `-.000000E 00` elsewhere, so its zeros were plus. p.13 says only "regarded
   as zeros". IOBLZ in `iocs_in.strap` switches it; the default is NWL's. Two
   releases of IOCS are one explanation; it is not shown.
3. **F drops the 0 before the point when w has no column for it**
   (Kolmogorov, FORMAT 1020: F14.13 beside F14.12).
4. **A minus zero prints its sign**, under E and under F.
5. **NOT MADE:** BI-CHI's row 14 prints C2(15), which the program never
   assigns, as `9.99999999+614` under E14.8: a digit before the point and an
   exponent of three digits with no E. The word is not known (10\*\*615 needs
   an exponent past 1023, so its exponent flag was on). It says IBM's E
   conversion let such a word through, where ours calls FLIBER.

**The routines nobody holds: what the decks pin, 2026-12-24.** Not
reconstructed. Items marked TESTED are in `tests/check_fortran_lib_missing.py`
(host only).
- **SPLIN1(T,P,NN,W,G,2,1.0,1.0), SPLIN2(T,P,NN,W,TIME,PVR)** (LASL; NECKLACE
  cards 303-307). SPLIN1 is called once and leaves its result in W, 500 words;
  G, 500 words, is only passed to it. SPLIN2 takes one abscissa; PVR has 3
  words and PVR(1) is the value (the other two would fit the derivatives:
  a guess).
  - **TESTED: they are a cubic spline.** POWER = PVR(1)\*TPWR(1) is printed at
    12 times. A cubic spline through the 176 pairs as transcribed gives 9 of the
    12 to all 7 digits; linear and four-point interpolation give none.
  - The other 3 are beside T(134) and T(174), whose digits the transcription
    marks as doubtful. With T(134) = 1.3306036E-02 and T(174) = 1.7888601E-02,
    and end second derivatives equal to their neighbours', all 12 agree.
  - The end condition M1 = 1.0 M2, Mn = 1.0 Mn-1 would be what "1.0,1.0" says
    (and 2 the choice of it). It rests on one printed number: INFERENCE.
  - **For decks/fortran's owner:** the two readings above for cards 43 and 50 of
    `la3115_necklace.data`, to be looked at in the scan (docs/lasl/LA-3115-MS,
    which is not in this checkout). Neither file nor note was changed.
- **SORTB(NN,T,P)** (NECKLACE card 303): from its place, sorts T and carries P.
  The sample's T is in order already, so nothing printed tests it.
- **MAXV(A,1,N,I,AMAX)** (NECKLACE 195, HOTFLO 225, 279): the largest of N
  words, its index and value. The second argument is 1 in every call (a stride
  or a first index; not told apart). NECKLACE stops its cycles or not by UMEX,
  so a wrong maximum would change the run; ties are not pinned.
- **GRF** (NWL; BI-CHI 673-722, Kolmogorov 392-421), 19 arguments: XMIN, YMIN,
  XMAX, YMAX; the grid's origin X, Y and steps DX, DY; two label counts; 0 for
  a new frame or 1 for the same one; the number of points; the X and Y arrays;
  their two strides (LA, LO = 1, and 2,2 for HANDY's pairs); a two-character
  plotting symbol code (2H54, 2H75, 2H12, 2H00); -1 or 0; 0. The meanings are
  from the calls and the variables' names, not from a write-up.
  - **TESTED:** it prints `0RANGE OVERFLOW` once for each CALL with any point
    outside the limits, four zero limits meaning the last ones: 7 and 4 lines
    in BI-CHI's two runs, recomputed from its data. Kolmogorov's 9 in each run
    are what the same rule gives by hand (types A 3, B 3, C 2, D 1), if FN's
    calls overflow by running on past its 500 words, as 1000 points must.
  - The frames themselves are printed in the reports and not transcribed.
- **CRTID(4HA38C), SETIT, GRSI(.06652,.06652,1.,.06652)** (NWL): called once at
  the start; nothing printed depends on them. SETIT with INTVL: below.
- **INTVL(Z)** (NWL): seconds since SETIT or the last INTVL, a real: 10.13 and
  9.567 for BI-CHI's two runs, 25.39 for Kolmogorov's one call. That BI-CHI's
  second is not larger than its first is what says "since the last".
- **MOVE(V,A,N)** (NWL): N words of A set to V: MOVE(0,IOBS(1),999) before a
  count, MOVE(0.,XP,5000). Its first argument is an integer or a real, so it
  copies the word. TESTED by nothing here: BI-CHI's OBS FREQ column would
  be wrong without it in run 2.
- **SEND(N,A,B)** (NWL): N words of A to B: BI-CHI saves X1 in X1ORIG and
  prints both.
- **HOTFLO's 14** (CLOCK, ASCL, ADV, DGA, DLNLN, SLLIN, SBLIN, CONVRT, PLOT,
  PLT, LINCNT, WLCH, WLCV, MAXV: the Basic Los Alamos Program Library). No line
  output is held, so only the argument lists pin them. CLOCK(T) is in minutes:
  TRUN = (TEND-TSTART)\*60.0 is printed as SECONDS.
- **FREQ** and **BOOL**: R3c above.

**R3e. STOP/RETURN/PAUSE/dump paths** to `$MCP`/`$ABEOJ`. Oracle: p.23's good-stop and bad-stop lists.

**R3e, the record (2026-12-24): BUILT** as `decks/fortran_lib/stop.strap`,
checked by `tests/check_fortran_iocs_job.py` on the emulator with a SCAFFOLD
MCP; **not yet run on the Bluespec model, and not run under MCP**. The pages
(C22-6751 pp.9, 10, 18, 23; C22-6678-1 pp.22-23, all read in the ink) are quoted
in its header.
- RETURN in a main program: FIRET, the files closed, then `$EOJ`. STOP: FISTP,
  the files closed, then `$ABEOJ`, whose dump, tape mark, release and messages
  are MCP's. FLIBER, the library's error exit, is FISTP in a real deck.
- **PAUSE is `$HOLD`, in line.** p.9's "contents of the instruction counter are
  displayed on the console numerical display" is what C22-6678-1 p.23 says
  `$HOLD` does. In a closed routine the address shown would be the routine's.
- END makes no code (p.10). A main program that runs into its END is not
  defined there; the compiler may want to emit FIRET.
- **The end of the system input is a good stop** (p.23), FIEOF. It first prints
  ` EOF ON $READER`, BI-CHI's last printed line. That IOCS and not MCP printed
  it is an INFERENCE (no held MCP text has it; `$READER` is the pseudo-IOD's
  name, C22-6751 p.27).
- **FINDING, a tension in p.23:** RETURN is a good stop "in a main program" and
  STOP a bad one "in a subprogram at any level"; p.9 has no such limit on STOP.
  CHITRAN's STOP stands in its main program. Taken as p.9 says.
- CHOSEN: the names, and what "closing-out" a file is (R3d item 5 below).
- Next: run the go job of check_fortran_iocs_tape.py to FIRET, so that `$EOJ`
  is taken by MCP itself.

**Test vehicle until R5.** The C22-6751 App. C STRAP subprogram (pp.34-35, transcribed), plus hand-translated STRAP equivalents of small DTIC programs.

### R4. Generator libraries and PROSA (medium)

- Build LFORTRAN/LPASSONE/LPASSTWO/LSMACONE and TFORTRAN.. type areas in the C22-6728-1 p.241 TOFC format: three-word entries, record number for ZTAKE, sort, control bits, memory address, size; at most 300 entries.
- Then UPDATE-30's librarian (SMADDMAC, SMREPLAC, SMYNONYM [so printed, p.241], SMUPDATE, SMDELETE, SMRENAME, SMARANGE), which the repo already lists as M-3.
- Sources: C22-6728-1 pp.228-250 (pp.240-241 [INK]). Oracle: the librarian's error list p.241.
- Resolve the origin-1000₁₀ question against `smac_7030.md` first.

### R5. RECONSTRUCT FORTRAN IV as the PH3 / PH2 / PH1 chain under the LPC (large: the biggest item)

**Sources.**
- The language: C22-6751.
- The chain and COMREC: C22-6729 pp.7-9 [p.7 INK].
- The library form: C22-6728-1.
- SMAC I: J28-6128.
- The IOD rewriting rules: C22-6751 pp.25-29.

**Analogues** (labelled), for phase algorithms where 7030 documents are silent:
- R23-9673 (FORTRAN II sections, generated tables, DO/subscript handling);
- IBFTC source for FORTRAN IV semantics.

**Order.**
1. **R5a. LPC.** Chain coordination and COMREC words 7.32-24.63 (C22-6729 p.8 [OCR]), and the MCP chain "LPC, STRAP, LPC, BSS". Only its interface is documented, so it is mostly CHOSEN.
2. **R5b. PH1** = the existing SMAC I, already reconstructed. Verify that its output feeds STRAP II under the LPC.
3. **R5c. PH3 syntax.** FORTRAN statements become SMAC II-level macro statements, emitted through LFORTRAN generators.
4. **R5d. PH2-1 data glean.** Symbol table, types, DIMENSION/COMMON/EQUIVALENCE/DATA, storage. Then **PH2-2/2-3**: expansion, then indexing (DO loops, subscripts to index registers).
5. **R5e. Object conventions** to reproduce:
   - transfer vector at cell 1, length in cell 0;
   - `VF,a1;VF,a2` argument words;
   - all 16 index registers saved;
   - integer-as-float-with-exponent-38;
   - logical in bit 59;
   - the initializing-routine call first in MAIN;
   - FORTRAN Program card size "all 1's" when FORTRAN generates it (C28 p.7, REPO-INK).

   **Oracles.**
   - *Behavioural, strongest available:* compile and run the DTIC programs (AD0646577 CHITRAN and its siblings AD0663887 and AD0665291; AD0685715) and the LASL decks (NECKLACE LA-3115-MS with its UHTREX sample; LA-3416 with printed output; HOTFLO LA-3428). Compare printed output digit for digit.
   - *Interface:* BSS accepts the deck, and the map is plausible.
   - *Language coverage:* every example statement in C22-6751, run as its own test.
   - **There is no oracle for generated code.** No LSTRAP listing is known (§2.2). Generated STRAP must be labelled RECONSTRUCTION, and only its behaviour can be checked.

   **Transcription first.** The DTIC/LASL decks need transcribing with the project's listing discipline. They are OCR-poor scans: read in the ink, card by card.

   **Size.** 7090 FORTRAN II's compiler is 35,099 FAP lines; IBFTC is 55,304 lines plus 18,749 library lines [DL, `wc`]. The 7030 version is generator-driven, so much of the code becomes generator-library content. Expect the largest single reconstruction in the project, comparable to or larger than STRAP II.

6. **R5f. FORTRAN IV under MCP end to end.**
   - `B TYPE,COMPILGO,FORTRAN` → LPC → STRAP II → LPC → BSS → resume load → run → output.
   - Depends on R0, R2, R3, R4, and E6 (STRAP II as a 7030 program under MCP).

### R6. The DTIC/LASL jobs as the acceptance suite

Status of each candidate oracle, updated 2026-12-02. The transcriptions
are in `decks/fortran/` (README), checked by `tests/verify_fortran_decks.py`
(in the suite). The language census and the ranking are in
`docs/fortran_census.md`.

| deck | source cards | input data | printed output | basis |
|---|---|---|---|---|
| AD0646577 CHITRAN (NWL 1967) | **transcribed, 416 cards** (FIOD, main, 4 SUBROUTINEs, 11 FUNCTIONs), ink-verified | **transcribed**: 6 cards and tape 4156; matches the printed MEAN and SD | **transcribed**, 12 pages, consistency-checked; FREQ = normal CDF to ~1e-6 | [INK] all |
| AD0663887 BI-CHI (NWL 1967) | **transcribed, 732 cards**, sequence BC000010-BC007320 | **transcribed**, coding form PDF p.30, 28 cards | **transcribed**, PDF pp.31-47, 429 records; statistics, Q and chi-square recomputed from the data | [INK] |
| AD0665291 Kolmogorov (NWL 1968) | **transcribed, 432 cards**, with the TYPE card and FIOD | **transcribed**: 8 cards from the handwritten sheet (PDF p.27), 20 values, read through the deck's FORMATs | **transcribed**, PDF pp.28-41, two runs, 159 records checked against their FORMATs; U(J) to 11 decimals, F(J) = FREQ to 2.5E-6, D(n); ALOG(1.) = 4.3E-15 | [INK] all |
| AD0685715 IMSCAT (1968) | FORTRAN IV, App. II, PDF pp.73-101, with STRAP subprograms at pp.86-89 and 93; **not transcribed** | — | App. III from PDF p.103 | ink (earlier); page map confirmed in the image 2026-12-03: App. II title p.73, listing pp.74-101, p.102 blank, App. III title p.103 |
| AD0642331 XPSTC (MITRE) | STRAP-level calling sequence only (OCR) | — | — | repo OCR |
| LA-3115-MS NECKLACE | **transcribed, NEK-4, 465 cards** (NEK-II on pp.58-68 is FORTRAN II) | **transcribed**: 87-card UHTREX data deck | **transcribed**, PDF pp.73-78, 304 records; parameter block exact against the data deck, cycles checked against the program's identities (their values need the missing MAXV, SORTB, SPLIN1, SPLIN2) | [INK] |
| LA-3416 | FIT, App. H, PDF pp.73-95; FITA, App. I, pp.96-109; **not transcribed** | App. G, PDF pp.71-72 | App. G, PDF pp.71-72 | OCR page map, boundary pages confirmed in the image |
| LA-3428 HOTFLO | **transcribed, 494 cards** (`$` FORMAT literals, no IOD) | 4 sets of 6 cards, PDF p.46, not transcribed | **none printed** (plots and tables only) | [INK] |

**The first end-to-end target is CHITRAN** (census §6): it is the only
deck whose input and output are both in hand, it uses no plot package,
and its only missing routines are FREQ and BOOL.

Two limits on "digit for digit":
- Several programs read tape or disk data (e.g. AD0646577's `IOD,TAPE,...,SAVE` and two disk files), which may not be printed. Those runs need the data reconstructed, or cannot be compared.
- A reconstructed math or conversion library can differ from IBM's in the last digits. Compare to a tolerance first, and record every differing digit as a finding about the library, not as a pass.


The scientific-workloads track (`docs/scientific_workloads.md`) starts after this.

---


### Next, after E7 step 1 (recommended 2026-12-02; owner: "Put recommendations in the plan and do them")

E7 step 1 is done: five user decks are transcribed and checked (`decks/fortran/`,
`tests/verify_fortran_decks.py`), and `docs/fortran_census.md` ranks CHITRAN
first for end to end. The compiler (R5) waits on STRAP II as a 7030 program
(E6). The runtime library (R3) does not wait on it. So two tracks run at once,
and their files do not overlap:

1. **N1. STRAP II on the 7030 (E6), the critical path.** Continue
   `docs/strap2_7030.md`'s order of work from where it stopped: step 4b-iii,
   MAIN Boxes 27-37 (GETFLD's address fields). Then on through MAIN, VALUE,
   Pass 2 and the output, each step compared with the host STRAP II
   (`strap/strap2/`). Until it runs, R5 cannot start.
2. **N2. The library CHITRAN calls (R3), STRAP-coded, no compiler needed.**
   Each piece runs on the model under a driver, and is compared with
   CHITRAN's own printed numbers where they pin it.
   - First, R3a: the calling-convention ruling (SIC vs LVI, AD0642331
     pp.58-59, read in the ink). Every routine below is written to it.
   - Then the routines `fortran_census.md` §3 says CHITRAN calls:
     - SQRT, a built-in;
     - the closed-library ALOG / EXP / SIN / COS / ATAN, the ones CHITRAN
       uses, from C22-6578 §4.9-4.11 where IBM's code is printed;
     - FREQ (the normal CDF, not in C22-6751). Its oracle is CHITRAN's
       THEO FR column, to about 1e-6, and Kolmogorov's F(J) to about 1e-6 (printed to 12 digits, but NWL's FREQ differs from the exact CDF by up to 2.2E-6; R3, done 2026-12-02);
     - BOOL (moves an 8-character word unconverted).
   - Then R3d, the slice of IOCS CHITRAN needs: a FORMAT read at run time,
     binary disk WRITE/READ/REWIND, and the decimal tape read, through MCP.
3. **N3. The deck follow-ups**, behind N1 and N2:
   - cite the FIOD unit suffix D/B by its page in C22-6751 (CHITRAN's
     `12B` / `10B`: the ink's B looks like 8);
   - transcribe IMSCAT (AD0685715) and LA-3416;
   - transcribe the input and output of BI-CHI, Kolmogorov and NECKLACE.
4. **The end-to-end goal:** CHITRAN compiled by the reconstructed FORTRAN IV
   under MCP, its printed output compared digit for digit with the report's
   (R6). A differing last digit is a finding about the library, not a pass.

## 4. Open questions, and what is unknowable

**Q1. Allen's compiler versus the shipped compiler.**
- Is the C22-6729 Fig. 1 generator chain Allen's Stretch compiler as shipped, later replaced by an undocumented "simpler, faster" one? Or is the chain itself that replacement? Both readings and their evidence are in §2.3 item 5; it is not decided.
- Allen's CGO slide says "Stretch compiler for Fortran replaced with simpler, faster compiler" [DL].
- Fig. 1 does show a processor and phases consistent with a macro chain [INK].
- The DTIC decks' LMAP suggests at least one later release.
- To settle it, get Allen 1981's text (F8) and look for a dated FORTRAN processor version string in any DTIC listing header.

**Q2. The calling sequence (D-2).** `SIC,$X15;B,name` (p.31, "must be") versus `LVI,$15,$+1;B,name` (App. C; AD0642331; LA-3629). **Ruled 2026-12-02 (R3a):** AD0642331 printed pp.58-59, read in the ink, says the compiler emitted `LVI, 15, $+1` / `B, FUNCTION` and that any other variation is illegal; C22-6751 (1963) prescribes SIC. The library accepts both; the reconstruction emits LVI. Still open: whether the 1963 release really emitted SIC.

**Q3. The transfer-vector length word.**
- p.31 says "first 18 bits of cell zero must contain an integer" and shows `XW,,ENDTV-BEGINTV` (a count field) [INK].
- App. C uses `XW,,2` [INK].
- C22-6729 p.184 uses `DD(BU),1.0` (NEXT.md open item, message 45).
- The loader reads `SRTVL`. The 7030 FORTRAN II-era answer is unknown.

**Q4. PPC and "A2".** What "PPC" (C22-6729 p.7) is. Whether a SMAC II deck description exists (only `A1` is printed).

**Q5. Generator origin.** The C22-6728-1 p.241 binary-deck origin 1000₁₀ versus `smac_7030.md`'s CHOSEN origin 0. **Answered 2026-12-24:** word 1000₁₀, now used (`docs/smac_7030.md`).

**Q6. Library contents and names.**
- Beyond the six closed functions, and FISIP/IOCS/SPTXT/UST, the library list is unknown until F1.
- What FISIP, SPTXT and UST stand for is unknown. My guesses are FORTRAN initialization, special text and a utility, and they are names-based guesses only.

**Q7. Segmentation encodings** (spec G8-G11). The link-program encoding, link-table mask, node-table encodings and TWS arc headers are not printed. Choosing from the IBLDR Overlay analogue is a reconstruction, not a recovery.

**Q8. LMAP and later options.** What LMAP produces, and what else the 1966-68 compiler changed. No manual edition later than May 1963 is held (F2 may answer).

**Unknowable without a find:**
- the internals of every phase (PH3, PH2-1..3), including their tables and diagnostics;
- the generator libraries' contents;
- the exact generated code;
- BSS's code size and in-core layout;
- the checksum algorithm (spec G3).

A reconstruction can be behaviourally faithful (same decks in, same printed output, same BSS map and messages) but not bit-faithful. Every generated word is RECONSTRUCTION until F1-F4 turn something up.

**Things I could not do or did not check:**
- C28-6066-6, C28-6274-1 and C28-6275-2 have no text layer and were not read.
- IBLDR's deck format is unverified.
- The LASL decks were grepped, not read.
- C22-6751 pp.1-14, 18-22 and 25-37 are OCR only.
- C28-6379 itself was not re-read; I relied on the spec.
