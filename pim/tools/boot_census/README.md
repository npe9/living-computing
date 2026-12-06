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

`form_shapes.tsv` (2026-12-05) holds the census shapes of the kinds
with a form (79, 80 since F3 (C), below). It keeps every shape first seen before instruction 1157 (u3e's
bench run), and one `(later)` row per kind that sums the rest. It was
filtered from that run's `full_shapes.tsv`. `ref/pu/routine_check.py`
(plan F2) reads it. That run kept no A[x] deref tag: `analyse.py` pads
four-field shape keys, so the column is always `-`.

F3 family (C) (2026-12-05): `enqueue_goal_with_priority` got a form
(`label_mdr1`). Its `full_kinds.tsv` form column is Y, its
`full_missing.tsv` row is gone, and `form_shapes.tsv` has its rows (80
kinds) from a re-run of the census on that branch: link + go counts
unchanged; shapes INTo/INTo 40 first 1142, INTo/REFo-REFo 8 first 1606,
INTo/REFo-INTo 12 first 173,575,787. The other rows are still 022d1dfe's.

F3 family (A) (2026-12-05): forms for `equal`, `not_equal`, `add`,
`subtract`, `exclusive_or`, `shift_left`, `shift_right`, `b_and`, `b_or`,
`b_exclusive_or` and `b_shift_right` (`or` has a form too, but the boot
never executes it). Their `full_kinds.tsv` form column is Y and their
`full_missing.tsv` rows are gone, leaving 91 form kinds. `form_shapes.tsv`
has one `(later)` row for each of them. All are first seen at 1457 or
later, from a census re-run on that branch. The link and go counts are
unchanged; the other rows' "first pc" column still holds 022d1dfe's
values.

F3 family (D), first milestone (2026-12-06): forms for `scsi_init` and
`scsi_where` (`ref/pu/readme/family_d.md`). Their `full_kinds.tsv` form
column is Y and their `full_missing.tsv` rows are gone. Both run once in
the boot, at 195,117,705 and 195,117,227 (go, past u3e), so they have no
`form_shapes.tsv` row: the census was not re-run (its shape column says
nothing for these outputs-only kinds).
