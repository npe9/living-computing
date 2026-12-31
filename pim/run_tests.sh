#!/bin/sh
# PIM/m regression suite: assembler, ISA table, Bluesim smoke and
# testbenches, formal BMC.
# Run from anywhere; the script changes to its own directory.
set -eu
cd "$(dirname "$0")"

echo "=== pimasm selftest ==="
python3 asm/pimasm.py --selftest

echo "=== ISA table check ==="
python3 asm/gen_isa_table.py --check

echo "=== PIMOS object-set census (every .sav decodes) ==="
python3 asm/census.py --check

echo "=== PIM/m to PDSS instruction name map (class sizes pinned) ==="
python3 asm/namemap.py --check

echo "=== IPL image pimm_ipl.kbn (every cell placed) ==="
python3 asm/kbn.py --check
python3 asm/kbndis.py --check

echo "=== runtime inventory (groups and sub-functions pinned) ==="
python3 asm/inventory.py --check

echo "=== built-in operand directions, from the PIMOS compiler source ==="
python3 asm/bltdir.py --check
python3 asm/pimm_stubs.py --check
python3 asm/psdpim.py --check
python3 asm/mekbn.py --check
python3 asm/pu_cfg.py --check
python3 asm/pu_sysinit.py --check
python3 asm/pu_smt.py --check

echo "=== held KL1 microprogram executed (ref/pu, rung U1 of docs/pu_microcode_plan.md) ==="
python3 ref/pu/check_pu.py
python3 ref/pu/check_hash.py
echo "=== held KL1 microprogram on a whole program (ref/pu/u2_append.py, rung U2: furthest point, not reached) ==="
python3 ref/pu/u2_append.py
echo "=== held KL1 microprogram on a multi-goal program, the boot and the scheduler held (ref/pu/u3_goals.py, rung U3 second and third steps, U3d first step: a compiled program to its answer) ==="
python3 ref/pu/u3_goals.py
echo "=== held KL1 microprogram on the IPL's own stream (ref/pu/u3e_ipl.py, rung U3e first step: pinned stop) ==="
python3 ref/pu/u3e_ipl.py
python3 ref/pu/u3e_merger.py
echo "=== the firmware's packet-receive routine 46eb fed the held CSP's goal packet (ref/pu/u3e_packet.py; u3e.md \"the goal packet into the PE\") ==="
python3 ref/pu/u3e_packet.py
echo "=== the atom supply at u3e's stop 475: held boot0's order on pimm.py, supply_atom_number on the held words (ref/pu/u3e_atom.py; u3e.md \"the atom supply\") ==="
python3 ref/pu/u3e_atom.py
echo "=== the table new_atom's slow arm reads, 3000 + decode index (the CSP's blttbl), sysinit's loader, the pseudo drain arm (ref/pu/u3e_blttbl.py; u3e.md \"the builtin table\") ==="
python3 ref/pu/u3e_blttbl.py
echo "=== the firmware's low KL1-B block: held words that form 200..20f (ref/pu/dcode_sites.py --check; u3e.md \"cell 202\") ==="
python3 ref/pu/dcode_sites.py --check
echo "=== the firmware-level model pimf on u3e's stream, every boundary equal to ref/pu (ref/pimf, docs/pu_fast_plan.md F1) ==="
python3 ref/pimf/pimf_vs_u3e.py
python3 ref/pimf/pimf_vs_u3e.py --injections
python3 ref/pimf/live_u3e.py
echo "=== the routine harness: the held words from the model's mid-run pre-states, census sample points (ref/pu/routine_check.py, docs/pu_fast_plan.md F2) ==="
python3 ref/pu/routine_check.py --suite
echo "=== F4: the counted run, the held words on held ipl:boot0/0 from u3e's boot, carried, pimf at every boundary (ref/pu/f4_count.py, docs/pu_fast_plan.md F4) ==="
python3 ref/pu/f4_count.py
# F4 twenty-ninth milestone (speed only, the same results): --boot and the
# injection table under PyPy when it is installed (about 2x), and the
# --boot run records the checkpoint set (ref/pu/f4_ckpt.py) that the
# table's pimf injections resume from
F4PY=$(command -v pypy3 || echo python3)
$F4PY ref/pu/f4_count.py --boot
$F4PY ref/pu/f4_count.py --injections
python3 ref/pu/f4_count.py --string-ops
python3 ref/pu/f4_count.py --to-processor
python3 ref/pu/f4_count.py --unifier-cells
python3 ref/pu/f4_count.py --families-check
python3 ref/pu/f4_count.py --segments-check
python3 ref/pu/f4_count.py --segments-injections
python3 ref/pu/f4_arms.py
python3 ref/pu/f4_arms.py --injections
echo "=== F6 (U5): the PSI-III's KL0 decode table (sysidat) and held KL0 instructions on syspsi against psi/kl0.py (ref/psi3) ==="
python3 ref/psi3/sysidat.py --check
python3 ref/psi3/sysidat.py --injections
python3 ref/psi3/kl0_check.py --suite
python3 ref/psi3/kl0_check.py --injections --check
python3 ref/psi3/kl0_count.py --check
echo "=== F3 families (A) and (B): the integer, vector and string built-ins on the held words from SYNTHETIC pre-states (ref/pu/synth_check.py) ==="
python3 ref/pu/synth_check.py --suite
echo "=== F3 family (D): the SCSI built-ins (scsi_init, scsi_where, scsi_command, scsi_abort, scsi_reset, scsi_bus_reset) on the held words from SYNTHETIC pre-states (ref/pu/synth_scsi.py) ==="
python3 ref/pu/synth_scsi.py --suite
echo "=== F3 family (E): the code and module built-ins (new_instruction, hash_on_constant, atom, predicate_to_code) on the held words from SYNTHETIC pre-states (ref/pu/synth_code.py) ==="
python3 ref/pu/synth_code.py --suite
echo "=== F3 family (H): the shoen, processor and timer built-ins on the held words from SYNTHETIC pre-states (ref/pu/synth_shoen.py) ==="
python3 ref/pu/synth_shoen.py --suite
echo "=== F3 family (G): data, unify and wait (tag_and_value, get_integer, read_atom, mark_element, wait_list, wait_vector_0, wait_vector, wait_constant, get_constant, jump, diff) on the held words from SYNTHETIC pre-states (ref/pu/synth_data.py) ==="
python3 ref/pu/synth_data.py --suite
echo "=== F3 family (F): the floating-point built-ins (23:E6, 23:FC, 23:FD, the bodies 22:CE / 22:CF, 23:6E on non-extended operands) on the held words from SYNTHETIC pre-states (ref/pu/synth_float.py) ==="
python3 ref/pu/synth_float.py --suite
echo "=== image-2 coverage of the pinned ref/pu runs (ref/pu/pu_coverage.py --check) ==="
python3 ref/pu/pu_coverage.py --check
echo "=== G4: the Bluespec PSI-III PU on the held KL0 WCS in lockstep with ref/psi3: kl0_check's samples, every syspsi word swept, the counted SIMPOS boot, the held census (bsv/run_psi3_lockstep.sh) ==="
bsv/run_psi3_lockstep.sh check synth sweep simpos held rest
echo "=== the Bluespec PU on the held KL1 WCS in lockstep with ref/pu (bsv/run_pu_lockstep.sh, rung U4a) ==="
bsv/run_pu_lockstep.sh
echo "=== F5: the machine around the Bluespec PU, no tape: the first 10000 instructions of ipl:boot/0 record by record, and the last stretch to Shell>> (bsv/run_pu_machine.sh; the whole boot is a manual run, ref/pu/readme/f5_machine.md) ==="
bsv/run_pu_machine.sh
echo "=== F5 clear_D_Cache: the CU's misc unit, a directed test (new code written through the D-cache, clear_D_Cache, the I-cache refills it from main memory; bsv/run_cu_clear.sh, ref/pu/readme/f5_cu.md) ==="
bsv/run_cu_clear.sh || echo "FAIL bsv/run_cu_clear.sh"

# the font sweep (2026-12-12, agent_rules "Fonts: greatest fidelity, no
# boxes"): every glyph a PSI test, app route or screen draws from here to
# the check below is logged when its font lacks it (WINFB_MISSING_LOG) or
# when the default font's partner draws it (WINFB_PARTNER_LOG);
# tools/font_sweep.py check fails the suite on one ALLOW_RUNS/ALLOW_PARTNER
# do not list
FONT_SWEEP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pim_font_sweep.XXXXXX")
WINFB_MISSING_LOG=$FONT_SWEEP_DIR/missing.log
WINFB_PARTNER_LOG=$FONT_SWEEP_DIR/partner.log
export WINFB_MISSING_LOG WINFB_PARTNER_LOG

echo "=== PSI side: the Librarian's loader, .ptf templates to class objects (TM-388 cases, known plaintext) ==="
python3 -I psi/test_librarian.py

echo "=== PSI side: the KL0 interpreter on compiled .ptf code (opcodes from known plaintext, convert/3 against PIMOS) ==="
python3 -I psi/test_kl0.py
python3 -I psi/fepread/check.py

echo "=== PSI side: the ESP compiler (ours) against paragraph.ptf, and the SIMPOS stand-ins ==="
python3 -I psi/test_espc.py

echo "=== PSI side: the held SIMPOS FEP logs into PIMOS (step 3n; the live run's tape replayed, the live run opt-in) ==="
python3 -I psi/test_fep_bridge.py

echo "=== PSI side: MENDELS (IFS No.61), its KL1 half on PIMOS and its ESP half on the PSI, linked by string I/O (the live run's tape replayed, the live run opt-in) ==="
python3 -I psi/test_mendels.py

echo "=== PSI side: kl1graph (IFS No.7, PP), its KL1 half on PIMOS and its ESP half on the PSI (the live run's tape replayed, the live run opt-in) ==="
python3 -I psi/test_kl1graph.py
echo "=== kl1graph again: a KL1 program stepped to its termination (replayed) ==="
python3 -I psi/test_kl1graph_link.py
echo "=== ExReps (IFS No.6): its ESP half replayed against three live 2-PE runs ==="
python3 -I psi/test_exreps.py
echo "=== pmonitor: its ESP half replayed against two live runs; the manual's printed chart, dot for dot ==="
python3 -I psi/test_pmonitor.py
echo "=== gpsstap (IFS No.60): its ESP half replayed against two live runs, the plans checked against the example's files ==="
python3 -I psi/test_gpsstap.py
echo "=== Kappa-P (IFS No.13): its ESP half replayed against the live run, its answers and reports against the printed ones ==="
python3 -I psi/test_kappa_p.py

echo "=== PSI side: the PIMOS applications with one or two ESP files (IFS kind (a), psi/readme/pimos_esp.md), both halves (the live runs' tapes replayed, the live runs opt-in) ==="
python3 -I psi/test_lsirout.py
python3 -I psi/test_aligndp.py
python3 -I psi/test_colodex.py
python3 -I psi/test_dulcinea.py
python3 -I psi/test_alignsa.py
echo "=== PSI side: GOG, the parallel version (IFS No.53), its KL1 half on PIMOS (ref/native) and its ESP half on the PSI (the live runs' tapes replayed, the live run opt-in) ==="
python3 -I psi/test_gog_kl1.py
echo "=== lost programs rebuilt from their reports: Qute (TR-106); EPSILON/One (TM-746) on SIMPOS; the KL1 ones of ref/rcn on PDSS ==="
python3 -I psi/test_qute.py
python3 -I psi/test_epsilon.py
for t in ref/rcn/test_*.py; do python3 "$t"; done

echo "=== PSI side: seqanal, sme and celplace (IFS No.68, 32, 57; psi/app_link.py), both halves (the live runs' tapes replayed), and the constructs they added ==="
python3 -I psi/test_linked_constructs.py
python3 -I psi/test_seqanal.py
python3 -I psi/test_sme.py
python3 -I psi/test_celplace.py

echo "=== PSI side: cbcdss (IFS No.69, CAR), its KL1 half on PIMOS and its ESP half on the PSI (the live runs' tapes replayed, the live run opt-in; two outputs equal to the held files) ==="
python3 -I psi/test_cbcdss.py

echo "=== the gap register and the per-method stand-in audit (tools/gaps.py --check: docs/gaps.md and docs/simpos/standin_audit.tsv equal a fresh run; tools/test_gaps.py) ==="
python3 tools/gaps.py --check
python3 tools/test_gaps.py

echo "=== PSI side: the ESP class census per archive (apps_plan.md E5; the committed table equals a fresh run, about 35 s) ==="
python3 -I psi/esp_census.py --check

echo "=== PSI side: MENDELS's bind-phase drives (OURS input, quickcheck-style: a fixed net, seeded drives, shrinking), the stops they found pinned ==="
python3 -I psi/test_mendels_drive.py

echo "=== PSI side: MENDELS's printed Robot set (TR-792 p.24 Fig. 8): net, formulas, the tableau's empty automaton (FINDING), TR-500's form (psi/test_mendels_robot.py) ==="
python3 -I psi/test_mendels_robot.py

echo "=== PSI side: the SIMPOS top level, the debugger's listener starts a held program in a new process (step 3o) ==="
python3 -I psi/test_boot_route.py
python3 -I psi/test_esp_route.py

echo "=== PSI side: P5b steps 1-2, the held Pseudo PIM/m CSP (pimmcsp) census and its machine boundary ==="
python3 -I psi/test_csp.py

echo "=== PSI side: P5b step 3, the held CSP's impl loads pimm.MEkbn into a pseudo PE's memory (oracle: the file, word for word) ==="
python3 -I psi/test_csp_impl.py

echo "=== PSI side: P5b step 4, the held CSP's ipl loads pimm_ipl.kbn and puts ihp/stadr/bmadr (oracle: ref/pu/u3e_ipl.py's loader, word for word) ==="
python3 -I psi/test_csp_ipl.py

echo "=== PSI side: u3e past idle, what the held CSP sends at and after start (start_pimos 20c / 200, the goal and read packets, halt_check's answers) ==="
python3 -I psi/test_csp_after_start.py

echo "=== PSI side: F4 ninth milestone (decision 13), the held CSP's send_to_FEP reads the firmware's two FEP command packets; where its device side stops ==="
python3 -I psi/test_csp_to_fep.py

echo "=== PSI side: P5b step 5, the held CSP makes its pseudo PE processes (pseudo_multi_psi create/8) up to physical word 5; csp_pe_state's font ==="
python3 -I psi/test_csp_pmp.py

echo "=== PSI side: the CSP console (psi/csp_console.py): the held commands and help, the maintenance path, the printed console line ==="
python3 -I psi/test_csp_console.py

echo "=== PSI side: window M11's live view, the stand-in SIMPOS on tools/winview (recorded sessions = the scripted pins) ==="
python3 -I psi/test_live.py

echo "=== PSI side: the TM-134 tutorial from login: Pmacs typing (P1), the Librarian's Catalogue and Compile, the debugger run (T5) ==="
python3 -I psi/test_tutorial.py

echo "=== PSI side: the TM-134 tutorial's ends (T1, T6): the typed login as me/me to shut down; garbage collection (C7); stop_watch and call_counter (S24) ==="
python3 -I psi/test_tutorial_me.py

echo "=== PSI side: CHAL (IFS No.15), the first SIMPOS-only application: the README's session to halt, its solutions matched (psi/readme/chal.md) ==="
python3 -I psi/test_chal.py
echo "=== PSI side: SAM (IFS No.27), reconstructed: the reports' printed results, a session from the system menu (psi/readme/sam.md) ==="
python3 -I psi/test_sam.py

echo "=== PSI side: Kappa-II (IFS No.12): the manual's session from login to TERMINATE, Table A's searches and the example records matched (psi/readme/kappa2.md) ==="
python3 -I psi/test_kappa2.py

echo "=== PSI side: SIMPOS's file manipulator and the Librarian's Execute/Save/Load/Classes/Info, from the system menu (psi/readme/simpos_tools.md) ==="
python3 -I psi/test_simpos_files.py
echo "=== PSI side: the Librarian's 5.0 menus, packages and environments (psi/readme/simpos_tools.md §2b) ==="
python3 -I psi/test_librarian_menus.py
echo "=== PSI side: the spooler manipulator, virtual_printer, the file manipulator's pattern search (psi/readme/simpos_tools.md §1a) ==="
python3 -I psi/test_spooler.py
echo "=== PSI side: the printer system: HARDCOPY, printer, remote print (psi/readme/spooler.md) ==="
python3 -I psi/test_printing.py
echo "=== PSI side: the user process list, the process manipulator and the whiteboard item (psi/readme/simpos_tools.md §1b) ==="
python3 -I psi/test_procman.py
echo "=== PSI side: the speaker, sound_generator play/2: the held CSP's music and GOG's sound editor (psi/readme/sound.md) ==="
python3 -I psi/test_sound.py
echo "=== PSI side: the RS-232C line: GOG's held protocol at both ends of a pseudo-terminal, and a game over it (psi/readme/rs232c.md) ==="
python3 -I psi/test_rs232c.py
echo "=== PSI side: the Coordinator of TR-061: the printed table, the experts, the meta-commands (psi/readme/coordinator.md) ==="
python3 -I psi/test_coordinator.py
echo "=== PSI side: LIA-net: the NCP stand-ins on a simulated medium, Talk, the lia login to PIMOS from its tape (docs/lia_net.md) ==="
python3 -I psi/test_lianet.py
echo "=== PSI side: PROTON, rebuilt from TR-226 / TR-281 / TR-227 / TM-189: the printed ESP, the probing menus, the farmer program (psi/readme/proton.md) ==="
python3 -I psi/test_proton.py

echo "=== PSI side: SIMPOS as a development environment: the apps' sources in the tree, the host disk (two sessions, take-back replay), the edit-recompile loop for CHAL and a stand-in (psi/readme/simpos_disk.md) ==="
python3 -I psi/test_simpos_disk.py
echo "=== PSI side: a SIMPOS disk volume in an image file, and Kappa-II's raw disk units in one (psi/readme/disk_volume.md) ==="
python3 -I psi/test_disk_image.py
echo "=== PSI side: floppy files, driven by cil's installer and Kappa-II's backup as held (psi/readme/disk_volume.md) ==="
python3 -I psi/test_floppy.py

echo "=== PSI side: KNOV (IFS No.21): the manual's session to 終了, Figs. 4-5, 4-13 and 4-15 matched (psi/readme/knov.md) ==="
python3 -I psi/test_knov.py

echo "=== PSI side: Utter (IFS No.48): USAGE 1-4.4 on the repair route to halt, the held stop in fts##estimate on the held route (psi/readme/utter.md) ==="
python3 -I psi/test_utter.py

echo "=== PSI side: DISC (IFS No.50): INSTALL 3's second route, the three held output files matched, on to the display; the first route (ex_bunkaiseki) held stop and the OURS repair to the analysis (psi/readme/disc.md) ==="
python3 -I psi/test_disc.py
python3 -I psi/test_disc_nemuri.py
echo "=== PSI side: ICOTEXT (IFS No.46): a typed sentence through LAX and SAX (partly OURS) to its structure and generated sentence, to exit (psi/readme/icotext.md) ==="
python3 -I psi/test_icotext.py
python3 -I psi/test_icotext_lax.py
echo "=== PSI side: GRAPE (fuzclust, IFS No.29): the problem and participants, to the first datagram port (psi/readme/fuzclust.md) ==="
python3 -I psi/test_fuzclust.py
python3 -I psi/test_grape.py
echo "=== PSI side: GRAPE's printed matrices, trees and weights (TR-795, TM-860, TM-997) and GOG's printed searches (TR-720) on the held code (docs/trtm_findings_2026-12-28.md) ==="
python3 -I psi/test_grape_printed.py
python3 -I psi/test_gog_search.py
echo "=== PSI side: APRICOT/0 (in IFS No.21) on TM-676's printed examples (psi/readme/apricot.md) ==="
python3 -I psi/test_apricot.py
echo "=== KL1: the held multi-level load balancer on TR-796's N-queens programs, on PDSS (ref/pdss/README.md) ==="
python3 -I ref/pdss/test_mllb.py
echo "=== PSI side: SIMPOS's TCP/IP between two PSIs, over sockets on 127.0.0.1: net_spawn, FTP, talk, TELNET, mail, RPC, ROAM, files by NODE:: (docs/simpos/tcpip.md) ==="
python3 -I psi/test_tcpip.py
echo "=== PSI side: SIMPOS's Login PIMOS over TCP/IP: the held ends with PIMOS from its tape, and the held user's end with fep_remote.py's service (docs/network.md) ==="
python3 -I psi/test_tcplogin.py
echo "=== PSI side: PAPYRUS (IFS No.23): the held .pak files, the PROOF EDITOR, Load, a theorem as goal 1 (psi/readme/papyrus.md) ==="
python3 -I psi/test_papyrus.py
python3 -I psi/test_papyrus_link.py
python3 -I psi/test_papyrus_edit.py
echo "=== PSI side: CAL in ESP (IFS No.19): espc over cal2.12, the CAL window, Fig. 1's goal and the manual's linear-solver session to halt. (psi/readme/cal_esp.md) ==="
python3 -I psi/test_cal_esp.py
echo "=== PSI side: the PSI font editor (REC-S19) rebuilt from TM-112 and TM-115: the system-menu item, TM-112 ch. 3's first trip, screens vs PDF p25, a glyph saved and read back equal (psi/readme/font_editor.md) ==="
python3 -I psi/test_font_editor.py
echo "=== PSI side: ASTRON (RCN-astron) rebuilt from TM-587: the ATMS and rule solver, Figs. 9-11 node for node, labels against brute force (psi/readme/astron.md) ==="
python3 -I psi/test_astron.py
echo "=== PSI side: the FGHC system v1.33 (RCN-fghc_system) rebuilt from TM-177: the guide's session, Compiler window, tracer and algorithmic debugger (psi/readme/fghc.md) ==="
python3 -I psi/test_fghc.py
echo "=== PSI side: SEMACS (RCN-semacs) rebuilt from TM-784 and TM-639: the manual's worked examples, screens, guide and tree window on our Pmacs (psi/readme/semacs.md) ==="
python3 -I psi/test_semacs.py
echo "=== KL1: FLIB v1.0 (RCN-flib) rebuilt from TR-529: every predicate of the manual's index and section 9's printed programs, on PDSS (skipped unless ref/pdss/modern.sh native made it) and, with FLIB_SNAP, PIMOS (ref/flib/README.md) ==="
python3 -I ref/flib/test_flib.py
echo "=== PSI side: the PSI graphics tool (TM-785): every figure, both edit menus, the files; p28-40's generated program run, its window equal to the canvas (psi/readme/drawing.md) ==="
python3 -I psi/test_drawing.py
echo "=== PSI side: the formula editor (TR-171): the appendix's session and derivation line for line (psi/readme/formula.md) ==="
python3 -I psi/test_formula.py
echo "=== PSI side: Edips (TR-057, TR-087, TM-143 and TM-126's screens) (psi/readme/edips.md) ==="
python3 -I psi/test_edips.py
# the magnetic tape system and its manipulator (REC-S17), with ICOT's compiled
# Kappa-II tape code run on it (about 25 s)
python3 -I psi/test_magtape.py
# the system tracer, SIMPOS's KL0 tracer (REC-S15; about 35 s)
python3 -I psi/test_system_tracer.py
echo "=== PSI side: KWIC in ESP (IFS No.47): espc over kwic-esp-002, the top menu and its exit, INSTALL (4) dtc in the shell, the keyword sheet's stop (psi/readme/kwic_esp.md) ==="
python3 -I psi/test_kwic_esp.py
echo "=== PSI side: CIL v4.0 and SPEC (IFS No.40): espc over the held source, cil_install's SPEC compiler to its end, the workspace in the cil environment and the manual's goal A => {a/1}, B => 1 (psi/readme/cil.md) ==="
python3 -I psi/test_cil.py
echo "=== PSI side: the PIMOS performance meter (src_util/pmeter): rmonitor from the held paragraph.ptf classes, reached by 601/620 through the held pimfep front end; the manual's axes, fill, GC mark and scroll (psi/readme/pmeter.md) ==="
python3 -I psi/test_pmeter.py
echo "=== PSI side: ParaGraph: the held viewer replayed against two live runs with PIMOS on ref/native, the meters under real load (psi/readme/paragraph.md) ==="
python3 -I psi/test_paragraph.py
echo "=== PSI side: the SIMPOS shell and debugger rebuilt from the manuals: TM-786 p5's call, kappa2's shell_transient, kwic's alias; TM-181 p4-5's trace and error window (psi/readme/simpos_shell.md) ==="
python3 -I psi/test_simpos_shell.py
echo "=== PSI side: the SIMPOS whiteboard (TR-061, TR-046 p28 control#r/w, IPSJ 36239 p5-7) across Pmacs and the debugger, and the live view's host clipboard bridge (psi/test_whiteboard.py) ==="
python3 -I psi/test_whiteboard.py
echo "=== PSI side: Pmacs's documented features (IPSJ 114007, the CIL manual's command list, chal INSTALL, held call sites) on the stand-ins (docs/simpos/subsystems/pmacs.md §9) ==="
python3 -I psi/test_pmacs.py
echo "=== PSI side: Pmacs's kana-kanji conversion (IPSJ 114007 §4, SKK-JISYO as the dictionary) and its mark drawn (docs/simpos/subsystems/pmacs.md §9 row J, §4.2) ==="
python3 -I psi/test_pmacs_kanji.py
echo "=== PSI side: Pmacs's further commands (docs/simpos/subsystems/pmacs.md §9.7) ==="
python3 -I psi/test_pmacs_commands.py
echo "=== PSI side: the Pmacs follow-ups: the converted text underlined, the keyboard handler's conversion in every window (PF10, PF0-PF6), pmacs_window set_label_font/2 on the inferior form, the visited buffer flashed (docs/simpos/subsystems/pmacs.md §9.6) ==="
python3 -I psi/test_pmacs_followups.py
echo "=== PSI side: the font sweep: no missing-glyph box, the default font's partner, the band's kanji, the committed screens (psi/fonts/README.md) ==="
python3 -I psi/test_font_sweep.py
echo "=== PSI side: QUIXOTE (IFS No.11) on PIMOS and SIMPOS: its FEP sockets, the client's dialogue against the printed answers, the persistence manager's packets replayed (psi/readme/quixote.md) ==="
python3 -I psi/test_quixote.py
echo "=== PSI side: HELIC-II (IFS No.54) on PIMOS and SIMPOS: its linked session replayed, the screens, the engines' models (psi/readme/helic2.md) ==="
python3 -I psi/test_helic2.py
python3 -I tools/font_sweep.py check "$WINFB_MISSING_LOG" "$WINFB_PARTNER_LOG"
python3 -I tools/font_sweep.py scan | tail -1
unset WINFB_MISSING_LOG WINFB_PARTNER_LOG
rm -f "$FONT_SWEEP_DIR/missing.log" "$FONT_SWEEP_DIR/partner.log"
rmdir "$FONT_SWEEP_DIR"

echo "=== PDSS port: a KL1 program compiled and run on the 1992 KL1-B emulator ==="
ref/pdss/test.sh

echo "=== PIM/m reference model: a PIMOS predicate run from the IPL image ==="
python3 ref/pimm/test_jtoa.py

echo "=== PIM/m reference model alone: the IPL's own SCSI file service (prototype) ==="
python3 ref/pimm/ref_scsi.py

echo "=== The FEP stand-in alone: the window's ungetb (history recall) and the user's files on the host (ref/pimm/fep_fs.py: write, versions, wildcards, directories, delete/undelete/purge/expunge) ==="
python3 ref/pimm/test_fep_fs.py
python3 -I ref/pimm/test_uncovered_ops.py

echo "=== The FEP stand-in alone: the window device (titles, sizes, places, fonts, text buffers, who gets a typed line) and how ref/native/windows.py shows several windows ==="
python3 ref/pimm/test_fep_windows.py
python3 ref/pimm/test_fep_strio.py
echo "=== The FEP stand-in alone: sockets on the host's 127.0.0.1, the tcpip login service and its terminal (docs/network.md) ==="
python3 ref/pimm/test_fep_net.py
echo "=== The SCSI disk and tape over image files (ref/pimm/scsi_targets.py), command by command ==="
python3 ref/pimm/test_scsi_targets.py
echo "=== Several FEPs and a remote one (ref/pimm/fep_multi.py): the bus scan, 900-903 between FEPs ==="
python3 ref/pimm/fep_multi.py

echo "=== PIM/m reference models alone, one PE and several: wait_value on modules, codes and shoen handles; get_heap_size; X = X, @node, set_heap_alert; @priority of 12 arguments, list, unification_failure; clause_info, @node of 13 arguments waiting; calculate_priority_from_minimum against the held firmware's values ==="
python3 ref/pimm/ref_wait_value.py
python3 ref/pimm/ref_node_alert.py
python3 ref/pimm/ref_prio_list.py
python3 ref/pimm/ref_prio_min.py
python3 ref/pimm/ref_ifs_stops.py
python3 ref/pimm/ref_string_move.py
python3 ref/pimm/ref_merger_wait.py
python3 ref/pimm/ref_merger_inputs.py
echo "=== PIM/m reference models: a stream read by a goal and by a merger; eager read, unbound/2 and the binding order between 2 PEs (ref/pimm/ref_two_readers.py) ==="
python3 ref/pimm/ref_two_readers.py
echo "=== PIM/m reference model: S4's stale-hook fix ported (a parked goal is not woken by a hook left from a suspension on two variables; synthetic case and its injection, ref/pimm/stale_hook.py) ==="
python3 -I ref/pimm/stale_hook.py
python3 -I ref/pimm/stale_hook.py --inject

echo "=== PIM/m reference model, several PEs (rung M1, docs/multi_pe.md): PIMOS's seqgc and gc on 1, 2, 4 PEs ==="
python3 ref/pimm/m1_gc.py
echo "=== PIM/m reference model, several PEs (rung M2, docs/multi_pe.md): %read, %answer_value, structures across PEs; PIMOS's heap monitors on 1, 2, 4 PEs ==="
python3 ref/pimm/m2_read.py
echo "=== PIM/m reference model, several PEs (rung M3, docs/multi_pe.md): white and black tables, WEC, collections with live tables ==="
python3 ref/pimm/m3_gc.py
echo "=== PIM/m reference model, several PEs (rung M4, docs/multi_pe.md): the shoen across PEs, foster parents, WTC, %terminated, control and statistics ==="
python3 ref/pimm/m4_shoen.py
echo "=== PIM/m reference model: resource_low near the limit (TR-556 PDF p4; the margin the held firmware's quota), lockstep_shoen3's script on pimm.py (ref/pimm/test_resource_near.py) ==="
python3 ref/pimm/test_resource_near.py
echo "=== Multicore S0 (docs/multicore_plan.md 6): KLIC's placed nq13/nq12/nq8 ported into PIMOS; held sources, port edits, pinned N-PE runs judged again (the runs themselves: s0_nq.py --run, opt-in) ==="
python3 -I ref/pimm/s0_nq.py --check
echo "=== IFS applications on PIMOS (docs/ifs_apps.md): the pinned outcome table, the printed results in their archives, the runner's injections ==="
python3 -I ref/pimm/ifs_sweep.py --check
echo "=== IFS PIMOS entries the sweep never had, and the FGCS'92 benchmarks (docs/ifs_uncovered.md), on ref/native: the pinned outcomes, the printed results in their documents, the runner's injections ==="
python3 -I ref/native/ifs_uncovered.py --check
echo "=== B3 small-program oracle runner (docs/oracle_suite.md): the 21 KLIC 2.002 test/ ports, pinned outcomes re-derived against the held .out.cmp, the compare's injections ==="
python3 -I ref/pimm/oracle_suite.py --check

echo "=== PIM/m core (Bluespec) in lockstep with the reference model ==="
bsv/run_pimm_lockstep.sh

echo "=== U4b stage 1: the held WCS in place of the hand-written arms (put_value/integer/atom/nil), byte-identical to the default core (bsv/run_u4b_compare.sh; ref/pu/readme/u4b.md) ==="
U4B_OFF_SIM=$(pwd)/bsv/build_pimm/sim_pimm_driver bsv/run_u4b_compare.sh ground merge ptab pool conv

echo "=== Bluesim smoke ==="
bsv/run_smoke.sh

echo "=== Bluesim negative-opcode testbench ==="
bsv/run_neg_tb.sh

echo "=== Bluesim KL1-B execution testbench ==="
bsv/run_kl1b_tb.sh

echo "=== Bluesim NU testbench ==="
bsv/run_nu_tb.sh

echo "=== Bluesim link testbench ==="
bsv/run_link_tb.sh

echo "=== Bluesim routed NU testbench ==="
bsv/run_nu_routed_tb.sh

echo "=== Bluesim mesh testbench ==="
bsv/run_mesh_tb.sh

echo "=== Bluesim SDRAM store testbench ==="
bsv/run_sdram_tb.sh

echo "=== Bluesim FEP emulator against ref/pimm/fep.py (image file and SPI reader) ==="
bsv/run_fepemu.sh

echo "=== formal BMC (fixed PASS, buggy FAIL) ==="
bsv/formal/run_formal.sh

# --- window framebuffer box (window_hardware_plan.md H0/H1) ---
echo "=== Bluesim window framebuffer box against psi/winfb.py (PBM lockstep) ==="
bsv/run_win_tb.sh

echo "=== pim suite: PASS ==="
