# The languages 7030 sites wrote for themselves: what is documented

**Status 2026-12-25.** The list is `reading_notes/7030_software_census.md` §3.4. No
source of any of these survives that this project knows of, so whatever is built
here is a recreation from descriptions. This file says, for each, what is
documented, what is not, and whether a recreation is honest.

| language | site | what is in hand | recreation |
|---|---|---|---|
| IVY | Los Alamos | nothing but catalogue entries; the report exists | **blocked**: needs the report |
| COLASL | Los Alamos | a two-page digest, 1962 | **no**: it defines nothing |
| S2 FORTRAN | AWRE | a catalogue entry; recollections | **blocked**: needs the manual |
| S1 FORTRAN | AWRE | mentions | no |
| LISP 1.5 | MITRE | one paragraph on the implementation; the LISP manual | **a LISP 1.5, yes; MITRE's, no** (`lisp7030.md`) |
| Livermore FORTRAN | LRL | one memoir | no |
| BYU's FORTRAN variant | BYU | one uncited sentence | no |

## IVY (Los Alamos)

LAMS-2607, *The IVY System*, 1961; 270 pages by the OSTI catalogue (4836832), which
has no digital copy. By what is said about it (search summaries, not the report) it
is a load-and-go, one-pass algebraic compiler and assembler for the 7090 and 7030.

Tried 2026-12-25, by WebFetch and WebSearch only: the scan indexed at
`https://sgp.fas.org/othergov/doe/lanl/lib-www/la-pubs/00371060.pdf` answered with an
empty body, as it had for the census; the OSTI page refused the fetch; no other copy
turned up in a search. The site does not want programs, so nothing more was tried.

**What the owner can do:** open that address in a browser and save the PDF. FAS's
`docs1/LA-6943-H.pdf` (Lazarus et al., on computing at LASL) comes from the same
site and is history, not a definition.

**When it is here:** a complete language description with worked examples would make
IVY the best candidate of this list. Then: a host specification in `strap/ivy/` that
emits STRAP II, the report's examples as tests on the emulator, and the one-pass
compiler as a 7030 program after it. Nothing of IVY has been written, since all of it
would be invented. There is no `docs/ivy.md` for the same reason.

## COLASL (Los Alamos)

Held: K. G. Balke and G. Carter, "The COLASL Automatic Coding System", digest of the
1962 ACM National Conference, pp.44-45 (`thirdparty_software/`; both pages read, p.45
as a page image).

It gives:
- the input device, an IBM 9210 *Scientific Descriptive Printer*: a modified 026 punch
  and a three-case typewriter with half-line platen motion and a red shift;
- Fig. 1, its 132 characters; Fig. 2, ten constructed characters;
- Fig. 3, fourteen variable names; Fig. 4, seven formulas with sub- and
  superscripts, displayed division and radicals;
- Fig. 5, four sentences, which show a `Let ... for (i = ...)`, an `If [...] then set
  ..., proceed from #7`, and a statement of the ranges of variables;
- the principles: the sentence is the only thing that can have a name; red is
  comment; multiplication is implied.

It does **not** give: a grammar; the list of key words; types and declarations beyond
that one sentence; arithmetic rules; input and output; procedures; the punched code of
the 132 characters or of a half-line shift; anything of the compiler.

**Verdict:** a compiler for four example sentences would be ours with COLASL's name on
it. Stopped here. What would change that: LADC-5173, 70 pages (OSTI 4776020, no digital
copy), and for the characters the 9210 manual, IBM form R60-0034 (cited on p.44).

## S2 and S1 FORTRAN (AWRE Aldermaston)

*Manual for the S2 language*, Mary U. Thomas and Joan Knock, August 1964, 75 pages:
CHM catalogue 102724621 (page fetched 2026-12-25; it links no digital copy). Its summary,
as the catalogue reports it, has the S2 compiler run on the 7030 and accept a dialect
related to FORTRAN. The two BCS pages held in `thirdparty_software/` are recollections;
the one feature they single out is dynamic arrays.

**Verdict:** the manual would very probably support a recreation, as a dialect of the
FORTRAN front end already here. Without it the dialect's differences are unknown.
**What the owner can do:** ask CHM for a scan of 102724621. The UK National Archives'
ES 4/995 (S2 and S3, 1968) and ES 10/803 (S1, 1961) are in the inventory.

## LISP 1.5 (MITRE)

The software preservation page on LISP 1.5 implementations
(`https://softwarepreservation.computerhistory.org/LISP/other_lisp15.html`, fetched)
names Roland Silver and Paul Heckel and lists one document, Engelman's MATHLAB paper.
That paper (FJCC 1965, held; printed pp.420-421 read as page images) says more than this
repository had noted:

- **The system had one type of number, the rational**, an ordered pair of integers: 12/5,
  24/10 and 2.4 typed in all became 12/5 (p.420, "Numbers"). That is a real difference
  from the LISP 1.5 of the 7090, and MATHLAB's simplifier used it (p.420).
- It had `evalquote` at the top and the character reading functions (p.420).
- Its reference 12 is "P. Heckel, forthcoming MITRE Technical Report" (p.421). Whether
  that report appeared is **OPEN**; it is the document to look for (DTIC, MITRE's
  archive). M. Manove's INTEGRATE, MITRE TM-04204, is reference 13.

**Verdict:** the *language* is defined by the LISP 1.5 Programmer's Manual (M.I.T., 1962),
which is public, so a LISP 1.5 for the 7030 can be written honestly. The *program* Silver
and Heckel wrote cannot be recreated: nothing describes its inside, and the one thing
that is described, its numbers, is not in the LISP manual. `decks/lisp7030.strap` is a new
program and has the manual's numbers. Rational numbers after p.420 are a possible later
addition, labelled as from that paragraph.

## Others found on the way

None with a language description. The census's other site programs (2DE, FORSIM IV,
XPSTC and so on) are programs or utilities, not languages.
