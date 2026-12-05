# Boot census (2026-12-05)

The KL1-B instruction census of `pimm.py`'s full boot, used to size and
order `docs/pu_fast_plan.md`. A read-only wrapper; it edits nothing.

    python3 tools/boot_census/census.py OUT.pkl -- --reference --go --fep   # ~15 min
    python3 tools/boot_census/analyse.py OUT.pkl link,go PREFIX            # PREFIX_kinds.tsv, _missing, _shapes

`full_kinds.tsv`: every instruction kind executed, link and go, with count
and first index. `full_missing.tsv`: the kinds with no `ref/pu/setup.FORMS`
entry. Measured on master 022d1dfe (link 195,115,915 + go 8,558,059 =
203,673,974 instructions; 158 kinds, 79 without a form). The operand-shape
tables (several hundred KB) are not kept; re-run to get them.
