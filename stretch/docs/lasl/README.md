# Los Alamos reports with 7030 FORTRAN IV programs, fetched 2026-12-02

These are Los Alamos Scientific Laboratory reports, 1964-66, that print
FORTRAN IV programs written for the laboratory's 7030 (Stretch). They
are the LASL half of the candidate decks in
`docs/reading_notes/fortran_bss_plan.md` §3 R6. Transcriptions go in
`decks/fortran/` (README there).

Each was fetched from OSTI with plain `curl` and a generic user agent:
`https://www.osti.gov/servlets/purl/<OSTI id>`. All three fetches
returned HTTP 200 and a PDF.

**Terms.** The reports were written by the University of California
under AEC contract W-7405-ENG-36. Their notice pages carry the AEC
"Legal Notice" (a no-warranty statement) and OSTI's disclaimer. They
state no redistribution terms. So the PDFs stay on disk and out of git
(`.gitignore`), following the pattern of `pim/docs/nonlocal/lit/`. This
README and the checksums are in git, so the files can be fetched again
and verified with `shasum -a 256 -c`.

| file | report | OSTI id | pages | SHA-256 |
|---|---|---|---|---|
| `LA-3115-MS.pdf` | LA-3115-MS, *A Computer Program Concerning the Transient Temperatures of Fissioning Spheres Imbedded in Graphite* (NECKLACE) | 4007901 | 79 | `ba9abb9593e2af505a56eb42a51f2e1b637f2e17a07d719ae910b9bea24e9e9f` |
| `LA-3416.pdf` | LA-3416, *Computation of Electrostatic and Rapidly Pulsed Magnetic Fields* | 4533051 | 109 | `1c8a33eb26d0a142b287ca7b898cfc5b514125409e04cb9ac1a5c7daf3a229b0` |
| `LA-3428-MS.pdf` | LA-3428-MS, *On Power Transients in Propulsion Reactors Induced by Water Injection* (HOTFLO) | 4536365 | 57 | `73eac2653625dd301a8cbf1902ff89a4bc68152525af40e76da74a151031f627` |

The scans have poor OCR. Read the page image before citing anything.

Where the FORTRAN is, by PDF page. This is from an OCR keyword count, a
finding aid only, to be read in the ink. "S" marks a page with a
`SUBTYPE` card.

| file | PDF pages with source |
|---|---|
| LA-3115-MS | 49S, 50, 52-53, 54S-57S, 59, 64, 66-68 |
| LA-3416 | 73S-78, 80S, 83S, 87S-98S, 104S, 107S, 109 |
| LA-3428-MS | 38-42, 43S-45S |
