# Census of the boot0 route to "Shell>>" (2026-12-08)

A measurement, not a check. All figures are **pimm.py's** (a model), not the
held words. Run on master 203e1e82 under pypy3: 309 s CPU, 9.2 GB peak.
`boot0_shell.py` is the driver (boot0 body with fep.py serving pimos.ipl and
the .sav files as `u3e_atom.order` does, then kernel files and login as
`longrun_ipl --go --fep`; OURS: getb_unit 1 -> 2 at the first non-IPL open,
`m.ahead = True`); `analyse.py` reproduces `f4_count.py --census 62000`
exactly (118 kinds, 11 lacking, 138 instructions). The raw pickle
(8 MB) is not kept.

- First new_atom: instruction 61,255 (4,025 reductions).
- Link to supply_atom_number: 193,102,782. "Shell>>": **201,655,693**
  instructions, 11,838,097 reductions; runs dry at 201,661,171.
- 220 firmware kinds (pimf decode names); 35 lack a pimf routine (13 also
  no set-up form), 1,193,102 instructions: `full_missing.tsv`, by first
  occurrence; 11 of them before the first new_atom. Kind x operand-tag
  shapes: 5,500 (509 in lacking kinds), an undercount of arms.
- Device: 1,717 SCSI commands (SEND 859, RECEIVE 849, TUR 8, INQUIRY 1;
  1,592 in the link), 859 FEP requests (getb 760, read_open 30, ...),
  one scripted login event.
- Tables no held code writes: 3200+op read via 4e4f by new_atom 2d2
  (10,033, 10,031 before 193.1M), new_module 2d6 (502), unbound 2ef (20);
  D-code table 3d2/3d6/3ef; raise 2f2 73 times (code 16) on 1980/1b88;
  (10:42) under new_vector 8,331 times; cell 202 twice; wpkbb/wpkbl, [a0]
  once at START.
- Known order departures from the firmware: 102 (f4.md, second
  milestone), 374 (pimm.py suspension stubs), 61,911 (priority, decision 4).
