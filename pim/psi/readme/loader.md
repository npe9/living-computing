# `psi/`: The Librarian's loader (step 1): inputs, what it builds, results, known plaintext

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 63-305 -->
## Inputs (held)

| Package (declared) | File | Archive | Source held |
|---|---|---|---|
| pimfep, pimscsi, pimmcsp, pimmutil | `INSTALL.DIR/*.ptf` | `docs/nonlocal/psdpim.tar.Z` | no |
| mpsicsp | `INSTALL.DIR/mpsicspR.ptf` | same | no |
| paragraph | `object/paragraph.ptf` | `pimosobj.tar.Z` | `pimos.tar.Z` `src_util/paragraph` (83 `.esp`; release 3200 against the object's 3500) |
| kappa | `kappa2/ptf/kappa.ptf` | `ifs/kbms-clp/simpos/kappa2.tar.Z` | same archive (690 ESP files) |
| fts, qxt, sancho2, tour | `PTF/*.ptf` | `ifs/natural-lang/simpos/utter.tar.Z` | same archive (59 ESP files) |

That is 1,455 classes. Packages are keyed by the name each file
declares, so `mpsicspR.ptf` is package `mpsicsp`.

## What the loader builds

**Templates** (MEASURED on all 1,455 classes, no failures). The class
trailer is 13 terms anchored on the atoms `<class id>, template`:

1. the id and `template`;
2. two stamps;
3. the class-predicate code references;
4. the class slots as (name, flag, init) triples;
5. the instance-predicate code references;
6. the instance slots;
7. the local-predicate offsets;
8. a dynamic-predicate field;
9. the natures;
10. the referenced classes;
11. their union.

What was measured about these fields:

- **Code references.** Each one names the predicate whose header
  `(atom, kind<<8|arity, predh, 0)` points at that offset. Every
  reference resolves, and no header is left unreferenced.
- **Cell numbering (settled 2026-11-24).** A hash table spans
  `mask+1 + 2*keys + 2` cells (`ptfdump.table_span`), not its size
  word + 1 as ptfdump counted before.
  - The test: renumber every cell of the eleven packages with that span
    and count the headers whose head (predh) cell is not at offset - 2.
    Result: **0 of 32,901**. With the size word, 3,662 heads in 91
    classes were displaced.
  - Every local call (pmi `60`/`61`/`62`, target cell + 2 + signed 16
    bits) lands on a predicate's code: 35,542 of 35,542 (pinned by
    `test_cell_numbering`; with the old span that test fails).
  - Every class's code now ends exactly at `L` (554 of 554 in the six
    psdpim/paragraph packages; `ptfdump.py --check`, pins updated).
  - The size word is not a size. It is the miss offset: a key that is not
    found goes to cell + 2 + the word (`psi/fepread/ptfread.py`). In
    149 of 212 tables that is the cell after the table, where the word
    equals `mask + 2*keys + 1`. In 53 of the other 63 it is an
    instruction of the same predicate, such as a catch-all clause. In 10
    it is a cell tagged 0x96, which is UNKNOWN; `kl0.py` would refuse
    there. This is an ad hoc count over the eleven packages,
    2026-11-24.
  - The loader still finds each predicate by its header and renumbers
    from the header's offset; that is now the identity.
- **Term tags.** The trailer's term tags confirm more of the tag pairing
  in `layers/KL0.md` §2: list 2, strg 3, flt 10, svct 23, hvct 24 and
  mod 27, with code references as loc/cod plus a GC bit.
- **Slot flags.** 0x10 marks an attribute. Without it the slot is a
  component, and its name is `pkg##class$slot`, the renaming TM-388 §3.5
  describes. 0x02 means the initial value comes from the slot-init
  predicate (kind 0x22 or 0x32) at the code reference. 0x01 marks
  `slot is Class`. All three are witnessed against source (below). A
  slot declared without a value compiles to the constant 0.
  `slot := #Class` compiles to an init predicate, and `#"c"` compiles to
  a constant.
- **Header kinds.** All of them are witnessed by source: 0x25/0x35
  primary, 0x26/0x36 before-demon, 0x27/0x37 after-demon, 0x22/0x32
  slot initialisation, 0x11 local, 0x12 `$or$N`. Kind 0x26, a class
  before-demon, occurs once, in kappa. Kind 0x37 is matched to source
  119 times in kappa (ad hoc count over plaintext.py's matches, 2026-11-23).
- **The dynamic-predicate field.** It is 0 in every class but one,
  `tour##tt_belief_system`. There it is 19 pairs of (local offset, flag),
  and the source declares 19 `:- dynamic(P/N);`. What the flag means is
  UNKNOWN.

**Linearisation** (SOURCED: TM-388 §3.2 p.39). The order is depth-first
and the first occurrence wins. The class itself goes where `*` is, and
first if `*` is omitted. Loops are refused.

- Every held nature vector is fully qualified. The `.ptf` files contain
  no unqualified nature.
- One class writes `*` in the middle: `pimmcsp##csp_write_messages`
  (`_before, *, _after, ...`).
- A nature that is not loaded stays in the order as an opaque node, and
  the class is marked **partial**, because what that node inherits is
  unknown. Every unloaded nature in the held packages is a `simpos##`
  class.
- The implicit root, class `class` (TM-388 §3.6), is a flag on the
  class object and not a node in the order.

**Method combination** (SOURCED: TM-388 §3.4 pp.42-43). The before-demons
run in inheritance order. The primaries are tried as alternatives in
inheritance order. Then come the after-demons. Class methods and
instance methods combine separately, and locals are not inherited.

**Slots** (SOURCED: TM-388 §3.5). Attributes with the same name collapse
into one slot, and the first initial value in inheritance order wins.
Components stay distinct. OURS: slot numbers follow the order of first
appearance.

**Method and slot tables** (SOURCED in structure: Nakashima's thesis
App. A, Fig. A-1 p.241 and p.242).

- Each table has an index of 2^N entries, each a (base of synonyms,
  number of synonyms) pair, and a contents part in which a key's
  synonyms are contiguous.
- The hash is the key's low N bits.
- The method key is `k = n*2^24 + a + n`, and the slot key is the
  name's atom number.
- OURS: the table size (the smallest power of two that holds the keys),
  the atom numbers (interned in load order, 28,399 atoms), counting the
  receiver in `n` (the template's arity does), and the layout in words.
  With these choices the longest synonym chain is 6 (ad hoc probe over all class objects, 2026-11-23). The thesis reports
  1-2 for its own sizes, so its sizing rule is not ours.
- `Librarian.send` looks up a selector through the table.

**Method bodies** stay KL0. Each predicate keeps its cells as ptfdump
decodes them, for the KL0 interpreter of step 2.

## The after-demon order: a switch

`Librarian(after_order=...)`, or `--after` on the command line:

- **`'reverse'`, the default.** TM-388 p.42 says "what is first
  inherited is executed last". Its worked example on p.43 is
  `b1,b2,b3,(p1;p2;p3;fail),a3,a2,a1`. TR-044 p.20 agrees.
- **`'forward'`.** The thesis, p.243, prints `m :- b0..bn, p, a0..an`.

The TM-388 page images (PDF pp.54-55) were read for this.
`layers/ESP.md` §5 reported a conflict inside TM-388, but there is none:
the "in the order of the inheritance" sentence describes the AND
operation, and the next paragraph states the order explicitly. The
conflict is TM-388 and TR-044 against the thesis. In the held code it
matters for 11 combined methods, those with two or more after-demons (ad hoc count over `build_all()`, 2026-11-23).

## Results (2026-11-23)

### Per package

All 1,455 templates load and all 1,455 class objects build, with no
loops. A class is *partial* when it has an unloaded (`simpos##`)
ancestor. The nature columns count references, not classes.

| Package | Classes | Partial | Natures held / simpos | 0x25 | 0x35 | 0x26/0x36 before | 0x27/0x37 after | 0x22/0x32 slot init | 0x11 local | 0x12 `$or` |
|---|---|---|---|---|---|---|---|---|---|---|
| pimfep | 47 | 35 | 14 / 25 | 108 | 468 | 0/2 | 1/9 | 0/0 | 387 | 71 |
| pimscsi | 24 | 14 | 10 / 16 | 45 | 145 | 0/2 | 2/1 | 0/11 | 98 | 94 |
| pimmcsp | 281 | 96 | 283 / 106 | 254 | 1,805 | 0/9 | 5/26 | 8/24 | 1,593 | 673 |
| pimmutil | 51 | 38 | 24 / 55 | 19 | 190 | 0/3 | 3/4 | 0/17 | 543 | 387 |
| mpsicsp | 30 | 17 | 16 / 15 | 49 | 136 | 0/5 | 1/5 | 1/2 | 137 | 70 |
| paragraph | 121 | 16 | 61 / 52 | 114 | 512 | 0/1 | 4/1 | 6/3 | 851 | 910 |
| kappa | 797 | 176 | 472 / 419 | 530 | 5,014 | 1/78 | 8/119 | 18/306 | 7,675 | 7,447 |
| fts | 21 | 7 | 8 / 7 | 89 | 6 | 0/0 | 0/0 | 0/0 | 217 | 115 |
| qxt | 19 | 1 | 4 / 1 | 122 | 1 | 0/0 | 1/0 | 0/0 | 302 | 63 |
| sancho2 | 18 | 0 | 7 / 0 | 60 | 0 | 0/0 | 0/0 | 0/0 | 147 | 9 |
| tour | 46 | 4 | 0 / 8 | 183 | 13 | 0/0 | 2/0 | 0/28 | 447 | 85 |

Failures: none. Every trailer parses and every code reference resolves
to a header. The one unusual trailer, `tt_belief_system`'s dynamic
field, is decoded above.

### The "102 classes that need no SIMPOS" claim

The claim is in `../docs/simpos/README.md` §3 and `layers/FORMATS.md`
§2. Recomputed from the resolved graph over the same six packages
(554 classes):

| Edges followed | Free of SIMPOS |
|---|---|
| natures only (inheritance) | **338** (paragraph 105, pimmcsp 185, pimfep 12, pimmutil 13, mpsicsp 13, pimscsi 10) |
| natures + the trailer's referenced-classes vector | **104** (paragraph 56, pimmcsp 34, mpsicsp 7, pimmutil 4, pimscsi 2, pimfep 1) |

**The claim of 102 holds approximately, not exactly.** The comparable
measure is the second row, and it gives 104. The first row answers a
different question.

Where the old probe (`deps.py`) differs:

- **It is not deterministic.** Its loop memo depends on Python's set
  order. Rerun five times today, it gave 103, 102, 102, 102 and 102.
- **It treats slot names as class references.** It counts any trailer
  atom that equals a local class name. In `pimmcsp##dummy_kl1_value_cell`
  the slot `network_output_handler` is such an atom, so the probe calls
  that class dependent. That class is the only difference between its
  103 and our 104.
- **Its "unqualified natures" are not natures.** The two pimmcsp
  classes it reported (`kl1_remote_abortion_device`,
  `as_physical_device`, with `my_node_manager`/`node_manager`) were read
  from the atoms after the slot value `self`. Those atoms are slot names.

Over all eleven packages: 1,051 classes are free by natures and 369 by
natures plus references.

### Known plaintext (`plaintext.py`)

| Program | Templates with source | All aspects agree | Nature lists | Slots | Methods | Demons | Locals |
|---|---|---|---|---|---|---|---|
| paragraph | 109 of 121 | 107 | 109/109 | 607/608 | 557/558 | 5/5 | 712/712 |
| kappa2 | 739 of 797 | 734 | 739/739 | 2,957/2,957 | 5,539/5,693 | 206/206 | 7,562/7,570 |
| utter | 69 of 104 | 67 | 69/69 | 109/109 | 382/382 | 3/3 | 874/878 |

**Why "with source" is 739 for kappa.** Of kappa's 797 templates, 739
match an ESP class by name. 55 more are macro banks whose source is
held: their natures include `simpos##esp_macro_expander_for_compiler`,
and `plaintext.py` does not compare macro banks. The other 3 have no
source.

The earlier figures count differently:

- `required/NOTES.md`'s 794 is 739 + 55.
- The 696 in `archive_search_notes.md` is a case-folded file-level
  count.

utter has 69 matched templates, 6 macro banks with source, 3 more
classes with the macro-expander nature, and 26 with no source.

Five kappa classes and one paragraph class are defined more than once
in the source. Each is compared with its closest definition, which
biases those six toward agreement.

The 168 disagreements, each listed in `plaintext_disagreements.tsv`.
Their causes were **assigned by rule (INFERENCE), not checked row by
row**. A method or local row in a class that uses a macro bank is
attributed to the bank. A row in a class with an unparsed source item
is attributed to the parser.

- **159 in classes that use a macro bank.** The bank's generated
  clauses are not modelled. 153 of these are in two kappa
  `kappaRITR_*_interface` classes.
- **8 in classes where `esplex` failed to parse a source item**:
  `h_grade`'s `draw1/1`, and 7 locals in two kappa classes.
- **1 from the version skew**: `paragraph_version` has `"3200"` in the
  source and `"3500"` in the object.

No row falls outside these rules, and the test pins that. The rules
are coarse, though: a real disagreement inside a macro-bank class would
be attributed to the bank too.
Template names in two-byte JIS are decoded before comparison, and both
sides are NFKC-normalised.

<!-- end verbatim -->
