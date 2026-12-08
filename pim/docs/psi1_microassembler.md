# TR-021 and TM-161: ICOT's microprogram assembler and the PSI-I microword

Read 2026-12-08 from the three-engine OCR (`tools/ocr/README.md`); the
rows quoted below were checked on the page images (TR-021 PDF pp. 29, 32).
Both PDFs: `docs/nonlocal/lit/trtm/tr0021.pdf`, `tm0161.pdf` (row in
`docs/nonlocal/LIT_MANIFEST.md`). This closes `named_not_held.md` §3
item 1 ("Whether its source format bears on the PIM/m PU
micro-instruction fields is UNKNOWN").

## What they are

- **TR-021**, 高木茂行, 「汎用型マイクロプログラム・アセンブラ」, ICOT,
  8 Aug 1983. A customisable microprogram assembler in DEC-10 Prolog
  (kernel + a machine-definition file of about 1000 lines, a pre-processor
  and a linker). Chapter 4 is its application: **the PSI's (PSI-I's)
  microprogram assembler**, with the field names and encodings of the
  PSI-I microword (Tables 4.1-4.9, PDF pp. 29-36). PRINTED.
- **TM-161**, 立野裕和 (Mitsubishi), 高木茂行, 「汎用型アセンブラのPSIへの
  移植」, March 1986. The same assembler ported from DEC-10 Prolog to ESP
  on the PSI (about 3 person-months). Porting notes only: no field
  definitions. It names two real PSI microprogram sources used as
  benchmarks: the built-in `add` (96 steps) and `gc_mark` (1263 steps)
  (PDF p. 17). Neither source is held.

**Not held, and not a substitute:** the assembler itself, its
machine-definition file, any PSI microprogram source. The PIM/m PU and
the PSI-III are two generations later (PSI-I -> PSI-II -> PIM/m PU /
PSI-III); every PSI-I encoding below is **lineage, not the PU's
encoding**. Use it to name and to propose readings, then decide each on
the held words as before.

## The PSI-I microword, as TR-021 prints it (PRINTED, PSI-I only)

- Field names: DSTF (destination), SC1F, SC2F, MDF (multi-destination),
  SMF (shift mask), BYRF, BIRF (byte / bit rotate), ALF and EALF
  (operation; EALF picks arithmetic vs logical in type 3), ILL/IVI (tag
  immediate), S11F/S12F (source2 immediate), FF2F (extended flags). The
  PU's DSTF / SC1F / SC2F / ALF names (rassy) are the same family.
- Three object types; the assembler fills the type field, the waits on
  pdr/cdr, and the fall-through branch itself (§4.4.3.15).
- **Arithmetic (Table 4.4a):** `+`, `+ with_c32`, 24-bit `@+`, `*+`
  ("shift 64 bits and through or add 32 bits by SO, for multiply"),
  `-`, `- with_c32`, 24-bit `@-`, `/-` ("shift 64 bits for divide"); a
  Q register `qr` "for multiply/divide" (Table 4.3). So integer
  multiply / divide were microcode loops of shift-and-add steps on a
  64-bit pair, as `ref/psi3` found for the PSI-III (MEASURED there).
- **Logical (Table 4.4b):** and, or, not(s1) and, not(s1) or, xor,
  through, and_swap, or_swap.
- **Flags (Table 4.6, 4.8):** the arithmetic flags are `same_tag, c10,
  z24, s24, c24, v32, c32, p_area` (MSTR bits 0-9); program switches
  sw0-7; `jr_zero`; `tag2_0-7` (a tag bit of the source2 register);
  interrupts, bus and memory-busy conditions; option-board status.
- **Branching (§4.4.3.10-14):** `gosub` / `return` (relative, -256..255);
  `goto label`, `goto @jr` (indirect via JR), and a form that loads an address into JR (OCR garbled the mnemonic);
  `JR-` decrement (shares MDF); `if Cond goto` on a tag of a source2
  register or a flag; `case ir_opcode` and `case Cond base Label` through
  a **dispatch memory**, Cond = `tag(Bank, DR)` or the operand fields
  `ir0`-`ir3`.
- **Floating point (Table 4.3):** source2 `11 0XXX` = `frdr0-7`,
  "Floating Point interface 0-7" (and `oprdr0-7`, option interface). On
  the PSI-I the FPP is read as source2 registers; on the PSI/UX it sits
  behind EDR/EADR on the internal I/O bus (TR-714 Fig. 5).
- **Work-file registers (Table 4.1):** wf10-2d named: pcbr ... ttr,
  htr, the backtrack and return bases, `ecr` (wf2b) **Exception Control
  Register**, `mcr` (wf2c) **Mark Control Register**, `scnt` (wf2d)
  **Symbol Counter**. The PU's ECR and mcr carry the same names.

## Leads for open PU / PSI-III questions

1. **The 3000-33ff per-opcode table (u3e STOP 475).** On the PSI-I the
   dispatch tables were not written by microcode: the assembler wrote a
   `dispatch` file of case sites and entries (§4.5) and "a table
   generation program" made the data to load into the table. If the PU
   kept that practice, 3000-33ff may be loaded data (with the
   microcode, by the loader / CSP) and have no microcode writer at all.
   INFERENCE from lineage.
2. **Atom numbers.** The PSI-I keeps a Symbol Counter in the work file
   (wf2d `scnt`). With TM-290 pp. 30-31 (per-PE atom ranges, "to be done
   in firmware"), the PU's (10:68)/(10:69) supply reads as the
   multi-PE form of a firmware symbol counter. INFERENCE.
3. **Multiply / divide.** `*+` / `/-` with `qr` and the 64-bit shift-out
   bit SO (a flag operation moving SO to s32, Table 4.6b; OCR only, page image not checked) give names to look for in the
   PU's and syspsi's multiply / divide loops.
4. **Condition names.** `same_tag`, `c32`, `v32`, `z32`, `s32`, `jr_zero`
   map onto the PU's rassy `cond` names (`alf_same_tag`, carry, ...);
   the PU's CNDF codes are its own and are decided on the held words.
