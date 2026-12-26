# The software bring-up on the Bluespec model, 2026-12-24/25

The programs and checks added in branch `stretch-software-up` were developed on
the functional emulator (`stretch/emu`), and many headers and comments written
then say "not yet run on the Bluespec model". **This file supersedes those
remarks for the sections below:** each one passed on the model (bsc 2026.01 on
Linux, `CXX=clang++`), run section by section. `bsv/` was unchanged from master
a22c8e5f, on which the full suite was green.

**Not a full-suite verdict.** `tests/suite_bg.sh` has not been run on this branch.
Existing sections whose scripts changed (some `check_strap2_7030_main*.py` and
`_getfld.py`) have been re-run on the emulator, not all of them on the model.
Run at different commits of the branch; only test caps changed after them.

Model-side fixes this found, all in the tests: runaway caps written as
instruction counts, which the model takes as clocks (it needs 10 to 20 clocks an
instruction), and a checker that counted PASS lines.

Emulator only, too long for the model or not tried there: STRAP II assembling
its own source (`check_strap2_7030_disk.py SELF`), the all-deck runs,
`emu/check_fortran_jobs.py` (FORTRAN jobs under MCP from cards), IMSCAT, the full
PH1-as-SMAC set.

| section | command | clocks (longest bench, where reported) |
|---|---|---|
| FORTRAN IV compiler: the five user decks compile and assemble (strap/fortran4) | `python3 check_fortran4_decks.py` |  |
| The generator libraries and UPDATE-30's librarian | `python3 check_genlib.py` |  |
| The 7030 SMAC, its generators from a library's type areas | `python3 check_smac7030_library.py` |  |
| The 7030 SMAC's cards through STRAP II, against p.48's code | `python3 check_smac7030_strap2.py` |  |
| The 7030 STRAP II on the model: MAIN's SYN route (chart AE, MQS chart DE, MULTI's legal case), its symbol table against the host's bit for bit, and p.127's example (step 4d) | `python3 check_strap2_7030_main5.py` |  |
| The 7030 STRAP II on the model: the rest of chart AE's routes, MIBA, MBSPEC, TAILOR, the error message routine and PASS1 (INTOUT, END, $00), against the pages (steps 4d, 4b-iv, 4e) | `python3 check_strap2_7030_main12.py` |  |
| The 7030 STRAP II on the model: whole decks through its Pass 1 (C22-6678-1 p.48 first), units and symbol table against the host Pass 1's (the acceptance for Pass 1) | `python3 check_strap2_7030_pass1.py` |  |
| The whole 7030 STRAP II: cards in, binary cards out; C22-6678-1 p.48 against IBM's printed machine code (docs/strap2_7030_pass2.md) | `python3 check_strap2_7030_join.py` |  |
| The 7030 STRAP II with its files on the disk: input, unit files (INTOUT, INTIN) and binary cards, against the host's cards | `python3 check_strap2_7030_disk.py` |  |
| The 7030 STRAP II's Pass 2: the join of its text with Pass 1's and the tables | `python3 check_strap2_7030_p2_lib.py` |  |
| The 7030 STRAP II's Pass 2: VALUE (C22-6729 pp.54-60), every coded expression of a deck in four states of the symbol table against the host's (step 5) | `python3 check_strap2_7030_p2_value.py` |  |
| The 7030 STRAP II's Pass 2: UITER, Pass 2a and Pass 2b (DECODE, INSERT, the DD's), against the host phase by phase: table, counters, flags, binary, messages (steps 5-6) | `python3 check_strap2_7030_p2_passes.py` |  |
| The 7030 STRAP II's Pass 2: the binary cards (origin, flow, branch and full cards, every punch pseudo-op), every column against the host's (step 6) | `python3 check_strap2_7030_p2_punch.py` |  |
| The 7030 STRAP II's Pass 2 on whole decks: C22-6678-1 p.48 against IBM's printed machine code, and three decks against the host (step 6) | `python3 check_strap2_7030_p2_decks.py` |  |
| FP load test jb_af1c F200 (encoding) | `python3 verify_fp_load_f200_listing.py` |  |
| FP load test jb_af1c F200 (on the model) | `./run_program.sh ../decks/fp_load_f200.strap StretchFpLoadF200Tb` | 3638 |
| FP add arithmetic, ranges and signs jb_af1c F201A-B (encoding) | `python3 verify_fp_add_f201a_b_listing.py` |  |
| FP add arithmetic, ranges and signs jb_af1c F201A-B (on the model) | `./run_program.sh ../decks/fp_add_f201a_b.strap StretchFpAddABTb` | 4248 |
| FP compare tests jb_af1c F202A-F (encoding) | `python3 verify_fp_compare_f202a_f_listing.py` |  |
| FP compare tests jb_af1c F202A-F (on the model) | `./run_program.sh ../decks/fp_compare_f202a_f.strap StretchFpCmpAFTb` | 6325 |
| FP compare for range jb_af1c F202G1-10 (encoding; the run awaits the KR fix) | `python3 verify_fp_compare_f202g1_10_listing.py` |  |
| FP compare for range tests jb_af1c F202H-K (encoding) | `python3 verify_fp_compare_f202h_k_listing.py` |  |
| FP compare for range tests jb_af1c F202H-K (on the model) | `./run_program.sh ../decks/fp_compare_f202h_k.strap StretchFpCmpHKTb` | 1498 |
| FP add registers, indicators and zero sums jb_af1c F201C-E (encoding) | `python3 verify_fp_add_f201c_e_listing.py` |  |
| FP add registers, indicators and zero sums jb_af1c F201C-E (on the model) | `./run_program.sh ../decks/fp_add_f201c_e.strap StretchFpAddCETb` | 3028 |
| FP add to memory, the nine pairs of ranges, jb_af1c F204A (encoding; the run awaits the tie fix) | `python3 verify_fp_arith_f204a1_9_listing.py` |  |
| FP store low order, negative exponents, jb_af1c F211A5-6 (encoding) | `python3 verify_fp_arith_f211a5_6_listing.py` |  |
| FP store low order, negative exponents, jb_af1c F211A5-6 (on the model) | `./run_program.sh ../decks/fp_arith_f211a5_6.strap StretchFpSloA56Tb` | 304 |
| FP store test jb_af1c F203 (encoding) | `python3 verify_fp_store_f203_listing.py` |  |
| FP store test jb_af1c F203 (on the model) | `./run_program.sh ../decks/fp_store_f203.strap StretchFpStoreTb` | 1431 |
| FP random square roots jb_af1c pp.281-282 (encoding) | `python3 verify_fp_srt_random_listing.py` |  |
| FP random square roots jb_af1c pp.281-282, 40 passes | `python3 check_fp_srt_random.py` |  |
| FP random products jb_af1c F304 pp.261-263 (encoding) | `python3 verify_fp_mul_random_listing.py` |  |
| FP random products jb_af1c F304 pp.261-263, 40 passes | `python3 check_fp_mul_random.py` |  |
| IBOX-5 routine 1260 TEST 3 (interruption), bit-exact (jb_ax5b PDF pp.24-25) | `python3 verify_ax5b_160_test3_interrupt_listing.py` |  |
| IBOX-5 routine 1260 TEST 3 when the system interrupts, ON THE MODEL (I6033) | `./run_program.sh ../decks/ax5b_160_test3_interrupt.strap StretchAx5b160T3Tb` | 18776 |
| IBOX-5 routine 1260 TEST 4 (indicator bits), bit-exact (jb_ax5b PDF pp.26-37) | `python3 verify_ax5b_160_test4_indicators_listing.py` |  |
| IBOX-5 routine 1260 TEST 4 indicators 20-63 set and cleared, ON THE MODEL (I6044) | `./run_program.sh ../decks/ax5b_160_test4_indicators.strap StretchAx5b160T4Tb` | 26341 |
| strap_asm and STRAP II agree on S on a D/DU DD and a radix on DD(N) (C28-6129 printed pp.27, 30; C22-6729 pp.98, 108-109) | `python3 check_dd_s_suffix_radix_n.py` |  |
| FORTRAN IV library: EXP SIN COS TANH and ** (decks/fortran_lib) | `python3 check_fortran_lib_math.py` |  |
| FORTRAN IV: what the decks pin of SPLIN1/SPLIN2 and GRF | `python3 check_fortran_lib_missing.py` |  |
| FORTRAN IV job: initializing stand-in, STOP, RETURN, PAUSE, end of input | `python3 check_fortran_iocs_job.py` |  |
| FORTRAN IV IOCS forms: NECKLACE, BI-CHI and Kolmogorov's printed records | `python3 check_fortran_iocs_forms.py` |  |
| FORTRAN IV IOCS by unit: reader, printer, punch, decimal tape | `python3 check_fortran_iocs_units.py` |  |
| FORTRAN IV compiler: C22-6751's example statements, compiled and run | `python3 check_fortran4_language.py` |  |
| FORTRAN IV compiler: CHITRAN compiled and run, its printed output | `python3 check_fortran4_chitran.py` |  |
| FORTRAN IV compiler: Kolmogorov, BI-CHI and NECKLACE compiled and run | `python3 check_fortran4_reports.py` |  |
| FORTRAN IV compiler: CHITRAN loaded by reconstructed BSS and MCP's loader, and run | `python3 check_fortran4_bss.py` |  |
| FORTRAN IV compiler: PH1 as SMAC generators on the 7030 SMAC | `python3 check_fortran4_smac.py` |  |
| DTIC user program: HAS, AD0642369, compiled and run, its printed page | `python3 check_dtic_has.py` |  |
