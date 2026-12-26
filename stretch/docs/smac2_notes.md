# SMAC II: what the held documents say, and what they do not

SMAC II is the language level between FORTRAN IV and SMAC I on the 7030. No
manual, bulletin, listing or sample of it is held or known. This file
collects every mention, so that a reconstruction of FORTRAN (plan step R5,
`reading_notes/fortran_bss_plan.md`) starts from what is printed.

**Nothing here is a SMAC II language definition, and none is proposed.**

Every page marked [image] was read as a page image on 2026-12-24. The search
covered `docs/ocr`, `docs/vision/manuals`, and the text layers of `docs/chm`
and `docs/dtic`, for "SMAC". Pages with no text layer were not searched.

## The one page that names it

C22-6729 (STRAP II Analysis Guide) p.7, Figure 1, "I-O Flow and Data Flow in
the IBM 7030 Processing System Compiling Chain" [image].

- One tall box, "PROCESSOR (SMAC AND FORTRAN IV)", stands beside "LPC
  (LANGUAGE PROCESSOR COORDINATOR)" and under MCP. It holds, from the top:

  | box | name | what enters from the right |
  |---|---|---|
  | PH3 | SYNTAX | FORTRAN IV |
  | PH2-1 | DATA GLEAN | **SMAC II** |
  | PH2-2 over a broken line, PH2-3 | EXPANSION, INDEXING | nothing |
  | PH1 | EXPANSION | SMAC I |

- An arrow leads down from each box to the next, and from PH1 to a separate
  box, "STRAP II (STRETCH ASSEMBLY PROGRAM)", where STRAP II source enters.
- The text says single-headed arrows "represent data paths for the
  requested levels".
- Under the figure, "REQUEST LEVEL (DETERMINED BY MCP)", with the "MCP CHAIN
  (OF PROGRAMS BETWEEN FIRST AND FINAL USE OF MCP)" for each level:

  | FORTRAN IV | SMAC II | SMAC I | STRAP |
  |---|---|---|---|
  | LPC | LPC | PPC | |
  | STRAP | STRAP | STRAP | STRAP |
  | LPC | LPC | LPC | |
  | BSS | | | |

Pages 8 and 9, the communication record, do not name SMAC I or II. They give
what any processor before STRAP II must set (words 8-10 and bit 7.40) [images].

### What follows from that page

1. SMAC II was a source level a user could ask for, not only an internal form.
   It has its own request level and its own arrow into the chain.
2. A SMAC II program went through data glean, expansion and indexing, then
   through SMAC I's expansion, then STRAP II.
3. So SMAC II's output was SMAC I or STRAP statements, and FORTRAN's syntax
   phase put out something that data glean could read. (DERIVED from the
   arrows. That PH3's output *is* SMAC II, statement for statement, is an
   inference.)
4. SMAC II shared the LPC with FORTRAN. SMAC I alone began with "PPC", which
   nothing held explains. It may be a misprint for LPC.
5. A SMAC II job had no BSS step. The page gives no reason.

## Pages that bear on it without naming it

- **C22-6728-1 pp.229 and 240 [image].** UPDATE-30 kept four generator
  libraries: LFORTRAN, LPASSONE, LPASSTWO, LSMACONE. "SMACONE" reads as SMAC
  I. p.240 says the tables of contents are used "by compilers to locate
  generators for expansion of FORTRAN and MACRO statements". That LPASSONE and
  LPASSTWO are the libraries of SMAC II's passes is an **inference** from the
  names. No page says which phase used which library.
- **C22-6728-1 pp.241-242, 244 [image].** One table format and one set of
  commands serve all four. The generators are "standard generator decks, as
  defined by the SMAC language" (p.229). So whatever PH2 did with LPASSONE and
  LPASSTWO, their generators were SMAC generators in form: origin 1000(10),
  one record each. Some table fields are kept for "the FORTRAN compiler": the
  memory address, the size, and the bits for synonyms.
- **C22-6728-1 p.7 [image].** The system is "MCP, ...
  STRAP II, FORTRAN, and the System Macro Language, SMAC I", with four Analysis
  Guides. SMAC II has no guide of its own in that list. Its place would be in
  the FORTRAN guide or the SMAC guide, and neither is held.
- **C22-6751 (FORTRAN IV) p.28 [image].** The SUBTYPE card's deck descriptions
  are FORTRAN, A1 ("SMAC source statements"), STRAP, BIN, DATA and FIOD. "A1"
  fits SMAC I. There is no "A2", and an unrecognizable field makes the processor
  skip skip the deck. So **the May 1963 FORTRAN manual gives no way to submit a
  SMAC II deck**.
- **C22-6678-1 p.7 [image].** The chains a TYPE card may name are FORTRAN, SMAC
  and STRAP, besides an installation's own. No SMAC II. p.47's SMAC program has
  both `TYPE,COMPILGO,SMAC` and `SUBTYPE,A1`.
- **7030 Performance Characteristics Vol. 1, March 1961, pp.2-9 to 2-11
  [image].** SMAC is "macro-instructions of the simple substitution type (but
  permitting macros within macros)", 4,000 instructions, coding completed.
  FORTRAN II source is "converted into a program suitable for further processing
  by SMAC"; 50,000 instructions, coding in progress. "Much of the processor is
  of a general purpose nature and is expected to be useful in other advanced
  programming systems the user may care to develop." The last sentence is the
  nearest thing held to a purpose for a SMAC II open to users.
- **J22-6532 p.3 (CHM 102634122) [image].** SMAC is "a link between the Assembly
  Program and the highly sophisticated compiler, Fortran", and "The 7030 Fortran
  processor will translate Fortran statements to SMAC statements". One SMAC.
- **J28-6127 (CHM 102634362), June 1961, p.2 [image].** Relocatable subprograms
  may be compiled from "source language programs consisting of either macro
  instructions on the one hand or FORTRAN statements on the other". One SMAC.
- **J28-6128 (CHM 102634360), June 1961.** The SMAC bulletin does not number
  itself I, and says "one pass" (p.2). Nothing in it is a data declaration, a
  subscript or a DO.
- **X28-6131, the programming system reference card, side 1 [image].** The
  compile-and-go chain drawn is "SMAC processor", then STRAP II. No SMAC II.

## A dating that fits, not a finding

The 1960 and 1961 documents speak of one SMAC. The two that number it are the
Analysis Guides (C22-6729, SMAC I and II; C22-6728-1, SMAC I). So the number
appears once FORTRAN's middle phases exist to be numbered. No page says so.

## What is not known

- The statements of SMAC II: their names, their operands, and whether they
  begin with M.
- What "data glean" gathered, and the form of its tables.
- What PH2-2 expands that PH1 does not, and why expansion happens twice.
- What "indexing" took as input. Subscripts and index registers are the
  obvious reading, and only that.
- Whether PH2 was SMAC I's processor run with another library.
- Which generator library belongs to which phase, and any generator in them.
- What "PPC" is.
- Whether SMAC II was ever documented for users, or released.

## What would settle it

The FORTRAN Programming Systems Analysis Guide, then the SMAC one (both named
on C22-6728-1 p.7). Any DTIC or LASL listing with a chain other than FORTRAN,
SMAC or STRAP on its TYPE card. A PROSA dictionary listing from an UPDATE-30
run, which would print the libraries' contents (p.230: a review of the
library, with every generator's name).
