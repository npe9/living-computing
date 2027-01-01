# `psi/`: The ESP compiler (step 3): the compiler, its later language points, the class census

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 490-724 -->
## The ESP compiler (step 3, 2026-11-24)

`espc.py` is OURS; ICOT's compiler is lost. It parses with the census
reader (`../asm/simpos_census/esplex.py`) and emits a `Template`, in the
form the loader builds, carrying its own constant pool. The code-shape
rules are in its docstring: registers, permanent variables, clause
chains and cut operands, each measured on the held code.

**What it may emit.** Only opcodes with a row in `kl0_opcodes.tsv`.
Anything else is refused as `CompileRefusal(construct, detail)`, and a
predicate that calls a refused local is refused with it. The largest
refusals over paragraph are: calls a refused local (215), `X+Y` on two
registers (157), `heap_vector/2` (101), `X/Y` (41), the
`double_bytes#` macro (37) and a head term (35) (`=\=`, 34, compiles as
blt 65 since 2026-12-01). Over kappa2,
all 739 classes with source compile now that `with_macro` is expanded
(below); before, 404 were refused whole for it.

**Macro banks (`with_macro`, TM-388 §3.7.3 pp.72-75, page images).** A
class `with_macro B` has its clauses rewritten by bank B's clause-level
rules, `Pattern => Expansion`, before compilation: head arguments, body
goals and their arguments, top-down, the result expanded again. A bank
inherits its `nature` banks' rules; its own are tried first
(INFERENCE: TM-388 states the inheritance, not the order).
`esp_macro_expander`, which every bank inherits, is SIMPOS and not
held; its standard macros are the compiler's own. Not modelled, and
refused by name as `macro rule` for the predicate that meets one: a
rule with a `when`/`where`/`with`/`by`/`:-` tail (15 in kappa2's
banks), and `==>` (one); a backquote was refused too until MENDELS's
expand_mdl step (2026-11-30), which reads it as TM-388 p.71 (see
psi/readme/mendels_drives.md "expand_mdl/1 and unary minus"). Measured over kappa2's banks:
about 3,811 rules, nearly all `@name => constant`. A bank whose source
is not held refuses the class as `with_macro` (utter: `cil_macro`,
`travel_fts_macro`, 10 classes). The structural witness: of kappa2's
1,323 exact predicates (measured when `with_macro` landed, before the
string built-ins), 822 are in the 406 classes with a bank, and 109
have source clauses a bank rule changed, so the expansion meets
`kappa.ptf` cell for cell.

**Structure** (`espc.py check`, against the held `.ptf`). Each class is
checked for natures, slots with their flags, the declared method and
local sets (refused ones included) and the demon set. Each predicate
pairs compiled cells with held cells in a position-independent form.
A disjunction is paired by where it is called from (`parent#k`), not by
its `$or$N`. The held numbering does not follow source order: in
`paragraph##receiver`, `send/7`'s disjunctions are numbered before
`draw_graph/6`'s, although the source has them after.

| | paragraph | kappa2 | utter |
|---|---|---|---|
| classes with source / compiled | 109 / 109 | 739 / 739 | 69 / 59 |
| natures, slots, methods, demons, locals agree | 109, 108, 108, 109, 109 | 738, 738, 736, 739, 736 | 59, 59, 59, 59, 58 |
| predicates compared | 1,051 | 10,641 | 521 |
| exact | 247 (23.5%) | 1,361 (12.8%) | 101 (19.4%) |
| registers only | 36 | 171 | 13 |
| moves and environment only | 196 | 2,651 | 107 |
| clause order | 73 | 313 | 9 |
| held indexes (switch tables), and other | 114 | 701 | 19 |
| held uses an opcode with no row | 245 | 3,828 | 193 |
| other (unclassified) | 140 | 1,616 | 79 |
| exact / all held predicates of the classes with source | 11.6% of 2,123 | 6.5% of 21,027 | 6.9% of 1,454 |

(Before `with_macro`, 2026-11-24: kappa2 335 classes compiled, 3,387
compared, 501 exact; utter 52, 464, 94. With `with_macro`, before the
string built-ins below: paragraph 991, 243; kappa2 9,971, 1,323; utter
515, 101.)

**The string built-ins** (2026-11-24): `string/3`, `new_string/3`,
`string_element/3` and `set_string_element/3` now have rows (below)
and are emitted. `new_string(S,L,T)` is emitted with S and T in one
register, the form of `make_num_string/3`. Adding them exposed an
older bug, now fixed: a permanent head variable met after a structured
head argument had already allocated the environment was never saved
(e.g. `total([X|R],L0,L)`). The fix alone moves paragraph from 246 to
247 exact.

There are no key collisions and no `$or$` paired with another arity in
paragraph or utter. Kappa2 has 14 pairs with another arity. The two
paragraph aspect misses are `paragraph_version`'s version slot
("3200" in the source, "3500" in the `.ptf`) and `h_grade`'s methods
(two items of `h_grade_n.esp` do not parse). The "other" class was
sampled by hand. In `receiver set_pred_pool/2`, the held code matches
a head vector element by element and cuts through a register. The
compiled code does neither.

**Behaviour** (`espc.py behave`). The 109 compiled paragraph classes
are loaded alone into a library, so a call that reached any class not
compiled here would refuse. Every call `test_kl0.py` makes gives the
same answer as `paragraph.ptf` alone:

- `predicate_num_switch_icon` gives inc/dec at 210/228/229/240;
- the `list_index_buffer` battery agrees;
- `scroll_bottom_icon`'s two primaries agree;
- `paragraph_version` gives "3200" (source) against "3500" (`.ptf`).

kl0's census of `paragraph.ptf` was rerun on the compiled classes with
the same calls. 88 methods have the same outcome and 87 are refused on
both sides. 46 are refused only on the compiled side: 35 for
`double_bytes#`, 5 for a refused local, 5 inherited by
`wshell_buffer` from `array_index_buffer`, where they are refused,
and 1 in a class not compiled (`rmonitor_version`, no source). 6 are refused only on the held side, at the unnamed opcodes
pmi ca and 36, so their equivalence is unchecked. No method runs to a
different outcome.

**Stand-ins** (`standin/`, scaffolding). `standins()` compiles them
into package `simpos` and flags each template. `kl0.py` then refuses
a method a stand-in lacks as a SIMPOS call, not as "no method". That
flag check is the second `kl0.py` change for this step. The first is
that `Code` takes a compiled template's own pool. `load_six()` does
not load the stand-ins, so `test_kl0.py`'s pins are unchanged.

Each stand-in method is labelled in its source as PRINTED (verbatim,
with the figure and page) or INTERPOLATED (ours, with what it was
interpolated from: the interface, the call sites in held programs,
the manuals). This is the owner's rule of 2026-11-24, so that any
method can be replaced if real source turns up. `test_espc.py` checks
that every method carries a label.

- `process`:
  - PRINTED: TM-100 Fig. 3.1, verbatim. That is the natures, the two
    class slots, `create/2`, `create_core/3`, the 18 instance slots
    (five of them initialised by code), `activate/2`, `resume/2` and
    `suspend/2`.
  - The printed `create/2` passes `PROCESS` in capitals, as printed. It
    is a fresh variable, and it is kept that way.
  - INTERPOLATED: the class slot `current`, and `self/2`. `:self(
    #process,P)` gives one instance, made with `:new` on first use and
    kept in `current`. It was interpolated from the call sites in the
    printed `stream:get/2` and `process:create_core/3`, and from 46
    pimfep senders.
  - INTERPOLATED: `inhibit_interrupt/1` and `allow_interrupt/1`, which do
    nothing. One process is modelled, with no interrupts. They come from
    the paired call sites in Figs. 3.1 and 3.6 and from the slot
    `mask_count`.
- `stream`: every method and slot is PRINTED, from TM-100 Fig. 3.6.
  Three printing errors are corrected and marked, since without the
  corrections it is not ESP.
- The classes the printed code creates or inherits are INTERPOLATED:
  - `list`: 13 methods, from the call forms in TM-100, TM-388 p.50 and
    the selectors in `required/classes.tsv`. Its elements are one
    Prolog list (OURS), frozen in its slot since F6-22.
  - `post_queue` (`add_object`, `remove_object`) and `waiting_queue`
    (`empty`, `hook`, `unhook`), from TM-100 §3.2 (1)'s prose (PDF
    p13-14) and the printed `stream`. Both are first in, first out, as
    TR-056 pp.12-13 says a stream is. The waiting queue is a list, not
    the printed doubly-linked list through `waiting_frame`.
  - `process_clock` (`create/2`).
  - `with_link` and `waiting_frame`: empty. TM-100 says only what they
    are for.
- `process`'s `tag_catch/5`, `/6` and `/9` are INTERPOLATED: each sends
  the method to the object through `:refute` (above) and catches
  nothing. The call forms come from kappa2 `inwin.esp:301` (/5), cal-esp
  `cm.esp:320` (/6) and pimfep's `on_after/4` registers (/9: object,
  method, arguments, tag, then a second object, method, arguments and
  tag for the abort path, then `pimos_abort`). TR-285 §4.2 (PDF p9-10)
  says catch/throw is multiple-level cut plus enforced failure; with no
  `throw` modelled, catching is the plain call.
- `string` (INTERPOLATED): `append/3` (a list of strings in, a new
  string out; 1,039 call sites in 14 programs) and `copy/3` (7), on the
  four string built-ins. Lengths are counted one by one, since `X+Y` on
  two registers has no witness.
- `symbolizer` (INTERPOLATED, PARTIAL): `string_to_list/3` and
  `list_to_string/3`, on the four string built-ins; their argument
  order (`List` before the string) comes from the call sites (kappa2
  `kap_serv.esp:677/681`, `motif.esp`, `retrieve2.esp`, `SRVCNF.ESP`;
  utter `tour_sit.esp:61`). The other 25 selectors are not stood in:
  most convert atoms or numbers and strings (`enter_atom/3`,
  `get_atom/3`, `get_number/3`, ...), and no witnessed built-in makes
  an atom from a string or back, while number conversion needs `X/Y`
  and a remainder, which espc refuses. The rest (`in/2`,
  `is_object/2`, the variable-tree methods) have no source or
  specification held. No pimfep or pimscsi method reaches
  `symbolizer` first in the census.

**Step 3c stand-ins** (2026-11-24), for the next blockers of the
census below:

- `channel` (PRINTED, TM-100 Fig. 3.7, verbatim): nature `stream`,
  the code-initialised slot `post_queue` that overrides stream's, and
  `send/3`, `receive/3`. Its `create/2` is the printed `stream`'s,
  inherited. Not stood in: TR-056 p14's `send/2`, `receive/2`, and class
  `message`'s `set_sender/2`, `get_sender/2`, which the printed bodies
  call.
- `bounded_channel` and `bounded_post_queue` (PRINTED, Figs. 3.10 and
  3.11, verbatim; no held code sends to them). The plain `attribute
  post_queue;` overrides channel's initialiser; `bounded_post_queue`'s
  before- and after-demons run on stand-ins (a third `put/2` on a channel
  bounded at 2 fails until a `get/2`). With `post_queue_for_message`
  (INTERPOLATED: nature `post_queue`, from TM-100 p15's "must be
  compatible") and `semaphore` (INTERPOLATED: nature `waiting_queue`
  from Fig. 3.9; tokens from TR-056 p11; `p_operation/1` fails at none,
  since one process could not be woken).
- `list_index` and `hash_index` (INTERPOLATED). Their representation is
  evidenced: kappa2's `kernel/flm/KPPOOL.ESP` (`kappa_list_index`, nature
  `list_index`) and `kernel/svm/SVHSH_IDX.ESP` (`kappaSVM_hash_index`,
  nature `hash_index`) read the base classes' slots directly. A
  list_index holds `first`, `'$$void'` or an entry `{Next, Object, Key}`;
  a hash_index holds `size` and `vector`, a vector of `size`
  list_indexes. The interface is TR-056 p8's `(3) Index` (object before
  key). `get_contents_with_key/2` gives `{Object, Key}`, as
  SVHSH_IDX.ESP builds and paragraph's `p_wshell.esp` reads. OURS: new
  entries go last, keys match by unification, and every key goes to
  bucket 0 (kappa.ptf's `get_list_index/4` compiles `hash/2` and `mod` to
  blt 6b and blt 44, but the firmware hash is lost).
- `process` (INTERPOLATED additions): `create/3` (a dormant child of
  the calling process; the four-atom area list, e.g.
  `[free,default,free,small]`, is ignored), from kappa2's `ITRSES.ESP`,
  `LOADER.ESP` and pimfep's `as_pimos_device process/4`, and the printed
  `create_core/3`; `allow_forced_event/1` and `inhibit_forced_event/1`
  (no-ops: one process, no abort); the accessors `sub_priority/2`,
  `user/2`, `world/2`, `password_list/2` and their setters, read off
  `as_pimos_device`'s `setup_process/3` (`password_list` is not a
  printed slot).
- `standard_editor` (INTERPOLATED, minimal): `pimos_window_editor`'s
  natures are `simpos##standard_editor, pimfep##as_pimos_device`, so
  `get_window/2` is standard_editor's (window.md §2.11). It gives a
  `window` slot that stays 0, since `pmacs_window` is not stood in: the 21
  methods now refuse at their next send, to 0.
- **An espc bug fixed on the way.** In a call, an argument computed into
  a register in step 1 was read from that register after a later
  argument's move had cleared it, so `fill(I+1, N, V)` passed N for
  I+1. `clear_way` now updates the placed argument. `espc.py check` of
  paragraph, kappa2 and utter is the same with or without the fix, so
  no pin moved; the hash_index stand-in's `fill/3` found it.

With them loaded:

- `pimfep##pimos_timer:on_after/4` gets past `simpos##process:self/2`
  and, through `tag_catch/9` and `:refute`, into the timer's own
  `do_on_after/3`; it refuses at
  `simpos##process:allow_forced_event/1`.
- `pimos_timer:stream/2`, which used to stop in kl0's `new/2` at the
  printed `post_queue` slot, now succeeds.
- The printed `put/2` and `get/2` run first in, first out
  (`test_espc.py`). `get/2` on an empty stream fails. The printed
  `suspend/2` fails for a process whose status is `nil`, and the
  stand-in's one process is never activated.

<!-- end verbatim -->
<!-- verbatim: psi/README.md@80154f73 lines 7124-7531 -->
## espc's register cache after an overwrite (2026-11-25)

**The fault.** `Regs` records what each register holds; a register
holding only a cached copy of a permanent variable (or a temporary with
no uses left) counts as free, and `Regs.lowest()` hands it out to be
written. Two writers did not then replace the record, so `where` still
named the register for the variable and a later read took the new
contents:
- slotset's put of the slot name (`ClauseCompiler.inline`), the window
  M5 case above: `Pane!h := Ih + Ch + 9` added the atom `w`;
- a built-in's output register when the output is a constant (`builtin`
  restores the register's old record around the call, and `bind_out` of
  a constant reads the register instead of binding it):
  `W = Z, vector_element(V, 0, 5), O!c := W` stored the element 5, not
  W. This one computed a wrong value silently.

**The fix.** `Regs.lowest()` drops the record of the register it returns
(`Regs.evict`), so whatever its caller writes, the stale entry is gone;
slotset also records the name's register while the name is in it.
Audited for writes without a record, each followed by `R.set` or
`R.drop`: `to_reg` (every `pick()`, the `prefer` path included),
`slot_get`, `arith`/`dest` (including the in-place takeover of a cached
Y), `build`, `get_value`/`unify_seq` (`hr`, `tr`, nested structures),
`unify`'s aliasing and expression cases, `builtin` (new_heap_vector,
new_string, the outputs), `bind_out`, `call` (each argument, the class
receiver's `a9`/`25`), `clear_way` (its direct `holder[i] = None` follows
`R.set(r, h)` of the moved value, which updates `where`), `head` and
`ensure_env`. Only the two writers above were unrecorded. Comparisons
(`blt 62`-`67`) and `set_*` built-ins write no register.

**Where it was live, and the compiled-output diff.** Every compile the
suite makes (54 stand-ins, paragraph, kappa2 and utter's held source,
fep_bridge's boot class, and each `compile_text` of test_espc,
test_kl0, test_fep_bridge and test_winfb: 3,246 class compiles) was
listed before and after, predicate by predicate (offsets and pool
displacements normalised). Five predicates of held source changed (seven
listings: utter's source is compiled once into `fts` by
`compiled_program` and once into its own packages by `check`), exactly
the five places the old compiler read a stale entry (a scratch detector
on the old compiler; two more stale reads are in predicates refused for
another reason, so emitted nothing):
- `paragraph##h_grade set_from_endl/5`: `X!end := End` stored the slot
  name `from`; now `End` is reloaded from its Y, as the held code does
  (`a2 02 01` before the `2f`);
- `paragraph##profiler_view_window has_been_reshaped/1`: an argument
  copied from r0 after a slot-name put there; now `a2 03 01`, the held
  cell;
- `kappa##kappaMDM_table_update $or$52/6`: one reload added after a
  slot-name put (the class's later pool displacements and one choice
  offset shift by that cell; nothing else in the class changed);
- `qxt##objterm` and `qxt##translator` `module_head/1` (one source
  shape): after `string_element(Str, 0, 0x236d)` the next
  `string_element` read Str from the register holding the character; now
  Str is reloaded from Y0, as the held `a4 00 00`.
The held cells were paired at these points for h_grade,
profiler_view_window and module_head; kappaMDM_table_update's was not.
The stand-ins and the boot class compile byte-identical. `espc.py
check`'s rows (24,531, all three programs) and kl0's census rows (six
packages 530, plain FEP 1,468, FEP with recipes 1,468) are identical
before and after: these predicates keep their class of difference.

**The test** is `test_espc.py` `RegisterCache` (both shapes, run on kl0;
its header has the observed injections). Its third test is a relative
found while auditing: a comparison marked its left operand's register
busy while it put the right one, so `X < X + 1` lost X (a KeyError for a
temporary, a TypeError for a head argument not yet saved); X's register
now keeps its record, as in `arith()`. Compiled output unchanged by it.

**`X*Y` on two registers** (the same day). espc refused it as having no
witnessed opcode, but kl0_opcodes.tsv has row blt 42 `multiply` since
step 3m (KNOWN-PLAINTEXT: paragraph##h layout/2 @73 `42 01 02 01`,
h.esp:21 `(Obj!num - 1)*Obj!x_space`, the product over the first
operand; kl0 runs it). `arith()` now emits it as it does add and
subtract. `X/Y` stays refused: blt 43's witnesses put the quotient over
the second operand (`43 01 00 00`, `43 00 01 01`), a shape espc does not
emit. Compiling the newly reachable code showed a crash of the same
family as the cache fault: in `C*Elm*4 + C` (paragraph##receiver send/7)
the right operand C was a head argument not yet saved in its Y; marking
its register `rhs` dropped its `where` entry, and the left operand's read
of C then allocated the environment with no register to save C from (a
TypeError). Such a register now keeps its record, as a temporary's did
since step 3c. (Injection, observed: that keeping reverted from a copy,
the setUpClass of `Behaviour`, both `Emission` tests and three
`Structure` tests ERROR with the TypeError, nothing else; restored by
copy, `cmp` clean.) Effects, row by row (`espc.py check`, all programs):
106 predicates that were refused (or `$or$`s of refused ones) now
compile and are compared: paragraph 1,241 -> 1,280 compared (exact 258,
unchanged), kappa2 12,816 -> 12,871 (exact 1,513 -> 1,514:
with_kappaMDU_table_with_pp tab/3), utter 568 -> 580 (exact 110 -> 112:
tour##tt_basic_predicate product/3 and product/6). No compared
predicate changes its class of difference; no exact one is lost. The
stand-ins and the boot class compile byte-identical (106 predicates are
new in the held programs' listings; the others differ only in their
refusal lists); kl0's census rows
(six packages, FEP plain and with recipes) are identical. Test:
`Language.test_multiply` (its injection, `*` as blt 40, fails it and
test_kappa2's exact count).

## Nested disjunctions and the cut in a `$or$` (2026-11-26)

Two fixes, one in espc and one in kl0. Found at window M10.

**espc: a disjunction's alternatives are its right spine** (`espc.py`
`alternatives/1`, used by `number_ors` and `disjunction`).
- `A ; B ; C` and `A ; (B ; C)` are one `$or$` of three clauses.
- `(A ; B) ; C` is two `$or$`s: the outer one's first clause calls the
  inner one. espc used to flatten it into one `$or$` of three clauses.

The rule is MEASURED on the held code. Every left-nested disjunction in
the census sources has the held `$or$` paths and arities the rule gives.
There are seven:
- paragraph p_menu.esp: `as_view_select_window read/2`;
- kappa2 user_if/pb/stwin.esp (lines 90-104 and 112-125):
  `pb_status_window get_number/3` and `get_font/3`;
- kappa2 `kappaMDM_parse parse_occ/3`;
- kappa2 `kappaCCT copy_table/1`;
- kappa2 `pb_bck_cell search_enzan_code/7`, twice. That predicate is
  refused, so it is checked only for the `$or$`s espc compiles.

utter has none. The stand-ins, the M10 held members, the printed
listings and the ESP in the tests have none either (a scan of their
parse trees), so nothing outside the census changes.

`read/2` also settles the right-hand case: its parenthesised right
argument `alt ; (C==mouse#l, ... ; !, Code='$$nil')` is one `$or$`. A
separate `$or$` would share four variables, but held `#1#1` has arity 3
and the tree is five deep, not six.

The clearest witness is held `get_number/3`, whose source is
`((equal_string(N,""),!,fail ; :get_number(#symbolizer,Number,N)) ;
Number = abort)`:
- `#1` is `c4` / call `#1#1` / `c0` / get `abort`;
- `#1#1` is `e4`, the `""` test, `d5` (`!, fail`) / `e0`, the send.

**kl0: a `$or$` has its own cut barrier** (`call_local` enters a kind
0x12 predicate like any other). Until now kl0 kept the caller's barrier,
so a cut in any disjunction cut the whole clause. That is Prolog's rule,
not ESP's:
- PRINTED, TM-388 §4.6 p.111 (PDF p.123), `!`: "If ! is used in an OR
  clause, the alternative of the OR clause is cut". Its Example 2 shows
  that the clause's own alternative is not cut.
- PRINTED, TM-388 App. G pp.161-162 (PDF pp.173-174): in Prolog the `!`
  also cuts the clause's alternative; in ESP it does not, and
  `relative_cut(1)` gives Prolog's effect "only after compilation".
- HELD-SOURCE: `get_number/3`'s `Number = abort` and `read/2`'s
  `Code='$$nil'` are dead code under the clause-wide cut.
  pb/hash.esp `search_and_get/5` writes `!, relative_cut_and_fail(1)`
  in a disjunction, which would be plain `fail` if `!` already cut the
  clause. Its held `$or$` has a `pmi db` there (rowed 2026-11-26 as
  relative_cut_and_fail, section "If-then-else").
- The manual does not state the nesting rule. That comes from the held
  rows.

Under the old kl0 the espc fix changed structure only: the probe below
gave `[]` at Y=0 with two `$or$`s as with one.

**Effects** (`espc.py check`, row by row against the flattening restored
by a monkeypatch):

| | paragraph | kappa2 |
|---|---|---|
| compared | 1,286 -> 1,289 | 12,963 -> 12,967 |
| exact | 258 (unchanged) | 1,518 (unchanged) |
| `$or$` paired with another arity | 2 -> 0 | 21 -> 18 |
| compiled only | 2 -> 0 | 134 (unchanged) |
| held `$or$` with no compiled counterpart | 11 -> 8 | 248 -> 244 |

- In paragraph, the two pairs were read/2's `#1#1#1#1` and `#1#1#1#2`
  (held arity 3, ours 2).
- In kappa2, the three pairs that went are `copy_table/1.11#2#1`
  (held 2, ours 3) and the two `search_enzan_code/7.11#5#{3,5}#2#2#1`
  (held 9, ours 6). The 18 that remain are not nesting; they were not
  examined.
- No compared row got worse:
  - `get_number`/`get_font` `#1` and `copy_table/1.11#2#1` moved from
    `other` to `moves and environment` and `clause order`;
  - the new inner `$or$`s compare as `registers`, `other` or
    `clause order`.
- The held arity-9 `search_enzan_code …#2#2#1` was paired with our
  flattened arity-6 `$or$` before. It is now its own `$or$` and is
  refused (it calls the refused `check_value_attribute/3`), so it counts
  as `$or$ of a refused predicate`. This is why kappa2's
  "calls a refused local" goes 3,336 -> 3,338.
- Utter is unchanged.
- Under the new kl0 rule, test_kl0.py, the behave census, the FEP census
  pins and the `QC_WIN=1` window benches are unchanged (19 of 20 quick
  checks passed; test_espc.py failed only on the two pins this change
  moves).

**Test**: `test_espc.py` NestedDisjunction.
- Shape: `p :- ((Y<1,!,fail ; Y>=5,R=b) ; R=c)` gives `$or$0` with two
  clauses, calling `$or$1` with two. The flat `q` gives one `$or$` of
  three.
- kl0: at Y=0, `p` answers `[[0, c]]` and `q` answers `[]`. Y=3 and
  Y=7 are controls.
- Held rows: `get_number`/`get_font` `#1` and `#1#1` are compared at the
  held arity, with `semantic` forms equal for three of them, and read/2's
  `#1#1#1#1#1-3` are compared.
- The injections and their observed failures are in the class header.

## If-then-else, `relative_cut_and_fail` and the `$or$` arity pairs (2026-11-26)

The open items of the section above. Three changes in espc, one in kl0,
one opcode row.

**What the sources say about `->`.**
- PRINTED, TM-388 App. B p.142 (PDF p.154): `->` is an operator, xfy
  1040, below `;` (1150) and above `,` (1000). So `C -> T ; E` reads as
  `;(->(C,T), E)`, and `C1 -> T1 ; C2 -> T2 ; E` as
  `;(->(C1,T1), ;(->(C2,T2), E))`.
- PRINTED, TM-388 §5.2 pp.119-120 (PDF pp.131-132): "ESP does not have
  ... IF THEN ELSE"; a conditional branch is written `Q :- P, !, S1;
  Q :- S2`. The manual prints no meaning for `->`.
- So the meaning is HELD-SOURCE, from the held rows below. The census
  sources hold 243 `->`: 238 as an alternative with something after it,
  5 as the last alternative, none as a bare goal.

**espc: `C -> T` in a disjunction is the `$or$` clause `C, !, T`**
(`espc.py` `if_then`).
- MEASURED: kappa2 IXMRSRHV.ESP `(Status = found -> Set_position =
  @rsr_mini_set_posi ; true)` is held
  `point_forward_or_backward_RSR/8.11#1`: `e4`, get `found`, `d0`, put
  2047, `f0` / `e0`, `f0`. Ours is cell for cell the same (`exact`).
- The cut is local to the `$or$` (kl0 gives each `$or$` its own
  barrier), so it removes the later alternatives and C's own choice
  points, as an if-then-else must.
- A chain is one `$or$`, one clause per alternative. MEASURED: held
  `kappaBFM_MDB_manager delete_buffer_object_1/5.11#1` (KP_BFMMM.ESP,
  three alternatives) is `c4 .. d0 .. c2 .. d0 .. c0`, arity 4. Ours has
  the same arity, and the same cuts and sends in the same order.
- A bare `(C -> T)` that is not an alternative of a `;` still refuses:
  the census has none, so there is no witness.

**A last alternative `C -> T` has an implicit `; true`.** When no
condition holds, the disjunction succeeds. This is not Prolog's
`(C -> T)`, which fails. MEASURED on three held predicates:
- IXMDELRSR.ESP `flag_maintenance_HV/8`, source `(Info == empty -> true ;
  Info == first_set -> true ; Info == last_set -> true)`. Held `#1` is
  three `f2` tests. Each test's else goes to the next test, and the
  last else goes to a final `f0` (proceed).
- IXMISRHV.ESP `search_set_root_to_leaf2/8`'s first clause: the last
  test is `f4 00 01 01`, and its else is a `f1`.
- PCPCLDAP.ESP `make_new_info_list/5`: `#1`'s else is `f0`.

espc appends a `true` clause to such a `$or$`.

**The held compiler inlines some `->` into the caller.** MEASURED,
kappa2 (a scratch survey of each caller's `$or$` count, source against
held):
- The rule: the disjunction is the clause's last goal, and its first
  alternative's condition is one test with a test-and-branch opcode
  (`==`, `\==`, `<`, `>`, `=<`, `>=`, `atom/1`, `integer/1`,
  `unbound/1`).
- What the held code does then: the test branches in the caller, the
  then-part follows it inline, and the else is the rest. When two or
  more alternatives remain, the rest is a `$or$`. Example: held
  `kappaIXM_RSR_heap search_set/11`'s `blt f4 02 00 09`, with `#1`
  holding `Q = 0 -> ... ; error` as two clauses.
- How well the rule fits: of the 48 such disjunctions that are their
  caller's only `$or$`, 41 are inlined by the count (4 of the other 7
  have three alternatives, where a first one inlined and the rest a
  `$or$` gives the same count). Apart from the two below, no disjunction
  that is not last, or whose condition is not one such test, is inlined.
- Exceptions:
  - Three disjunctions fit the rule but keep their `$or$`:
    `delete_BI/5`, `set_free_buffer_object/4` and `release_work_string/2`.
    `delete_BI/5`'s `$or$` has a test-and-branch inside, with no choice
    point.
  - Two whose conditions are two tests are inlined:
    `search_element/12.11#2` and `get_contents/4`.
  - What decides these cases is not settled.

espc keeps the `$or$`, which gives the same answers. Generating the
inline form would be new code: espc emits no `f0`/`f2`/`f4`/`f5`/`e1`.

`espc.py check` gives a caller that fits the rule its own cause, `under
an inlined ->` (`peels_into_caller`, `ClassCompiler.peeled`). Its
`$or$`s are numbered apart from the held ones, so the check does not
pair them. Before this, 22 such rows were compared against the wrong
held `$or$`.

**espc bug fixed: a lifted head expression's variables.** In a head
argument `No1 + No2`, espc makes a fresh variable and unifies it after
the body. A disjunction in the body did not count No1 as shared, so it
bound a variable of its own. MEASURED: kappa2 REPDB.ESP
`count_element(CFT, Bit_count, Count_limit, [P1|PR], No1 + No2) :-
(and(CFT,P1,0), !, No1 = 0 ; No1 = 1), ...` is held
`count_element/5.11#1` with arity 3 and No1 in A1. Ours had arity 2.
`get_used_lpn/5` had the same bug, refused as `unbound input`; it now
compiles (`moves and environment`).

**pmi db is relative_cut_and_fail** (`kl0_opcodes.tsv`, hand-written as
every row is; KNOWN-PLAINTEXT).
- All three held uses pair with `relative_cut_and_fail(1)` in source:
  - pb/hash.esp:166-168, `search_and_get/5.11#1`;
  - hash.esp:344, `search_and_remove/6.11#1`;
  - KP_MDMART.ESP:58, `add_record/5.35#2#1#1`.
  Each is `a7 00 00 01` (the 1 into A0), `db 00 00 00`, then the proceed.
- The meaning is PRINTED, TM-388 4.6 p.112 (PDF p.124):
  relative_cut_and_fail fails after `relative_cut(Level)`.
  relative_cut cuts "all alternatives below the level specified by
  argument Level (the depth of levels backward from the current
  level)". Example 1 on p.112, `P :- (Q, relative_cut(1), R ; S)`, cuts
  S and P's next clause. That is back to the barrier of the `$or$`'s
  caller.
- INFERENCE: Level is read from A0, because the operand bytes are
  `00 00 00` in all three uses.
- kl0 (`op_relative_cut_and_fail`): each entry barrier is now a `Level`,
  an int that keeps its caller's (`up`). db cuts to `b0.up` and fails.
  Only Level 1 and zero operand bytes are witnessed; anything else
  refuses.
- OURS: a last call counts as a level. The manual does not say.
- espc emits it as the held code has it, as a last goal only. The three
  held predicates stay refused for other reasons (`increment/2`, a
  back-quoted macro term), so they are not compared.

**The `$or$`s paired with another arity** (kappa2 18 -> 10, examined
one by one with `espc.py check` and the held dumps):
- 4 were under an inlined `->`. They are no longer paired.
- 2 were under an inlined `unbound/1` test (`check_search_index_value/11`
  `#1`), so `unbound` is in the rule.
- 2 were the lifted-head bug: `count_element/5.11#1` and
  `get_used_lpn/5.11#1#1`.
- 9 of the 10 left come from the held code order, an artifact of
  `canonical()`, not of espc:
  - First-argument indexing puts a list clause's code before the `[]`
    clause's. Held `search_ch_list_loop/8` is `c9` on the list, then
    clauses 2 and 3, then clause 1; its `c5`/`c3`/`c1` chain gives the
    source order.
  - `canonical()` numbers held `$or$`s in code order, so pairs swap:
    `search_ch_list_loop/8`, `search_delimiter_loop/5`,
    `get_substring_value/6`, `set_item/2` and `get_table_option/3`.
- 1, `merge_occ_element/11.11#6`, comes after a clause espc's reader
  cannot parse: kappa2 kernel/pcm/PCPROPMG.ESP:508, `To_number1 <
  To_number2, !` followed by a goal with no comma. The held reader accepted it, so the later
  `$or$`s shift by one.

None of the 10 is an espc code-generation bug.

**Effects** (`espc.py check`, row by row against the commit before):

| | kappa2 |
|---|---|
| compared | 12,967 -> 13,133 |
| exact | 1,518 -> 1,530 |
| refused | 5,021 -> 4,832 (`if-then-else ->` 129 -> 0) |
| compiled only | 134 -> 89 |
| under an inlined `->` (new) | 116 |
| `$or$` paired with another arity | 18 -> 10 |

- The 12 new exact rows: `delete_MDBbuffer/5`, `check_occ/2` and
  `get_child_info/5` were refused before, and nine `$or$`s were
  compared as `other`, for example `point_forward_or_backward_RSR/8.11#1`.
  A predicate refused at its `->` kept the `$or$` clauses compiled before
  the refusal, and those partial `$or$`s were compared.
- Paragraph and utter are unchanged.
- The stand-ins: `e_string`'s and `name`'s sorts (HELD-SOURCE
  `partition/4` with `->`) now compile.
  `espc.KNOWN_STANDIN_REFUSALS` is down to `pathname`'s two. M10's
  dedit.esp compiles whole.

**Test**: `test_espc.py` `IfThenElse`.
- Shape:
  - a chain is one `$or$` with `d0` after each condition;
  - a no-else chain ends in a lone `f0` clause;
  - relative_cut_and_fail(1) is `a7 00 00 01, db, f0`;
  - a bare `->` refuses.
- kl0:
  - the chain answers a, b, c;
  - `(gen(X), X > 1 -> R = X ; R = none)` answers only `2`;
  - with no condition true, the no-else chain succeeds with R unbound;
  - `hh(0, R)` fails, because relative_cut_and_fail(1) takes `hh`'s
    second clause too;
  - `kk(0, R)` with `!, fail` still answers `two`.
- Held rows:
  - `point_forward_or_backward_RSR/8.11#1` is exact;
  - `delete_buffer_object_1/5.11#1` has the held arity and cut/send
    order;
  - `search_set2/11` and `search_set/11`'s `$or$`s are `under an inlined
    ->`;
  - `count_element/5.11#1` has arity 3.
- The injections and their observed failures are in the class header.

## The ESP class census per archive (`esp_census.py`, 2026-11-28)

E5 of `../docs/apps_plan.md`: espc's parser and compiler over every held
ESP application archive (41 rows: 25 PIMOS archives with `.esp` files,
pax, whose 8 ESP files have no `.esp` name, and the 15 SIMPOS-only
applications), and the SIMPOS classes and built-ins each calls that kl0
and `standin/` do not provide. Census only: espc and kl0 are not
changed, the archives are read in memory, and only counts and names are
committed.

    python3 -I psi/esp_census.py --markdown | --detail | --check | --write
    python3 -I psi/esp_census.py --row chal

The table is in `apps_plan.md` §1 E5 (between generated markers), the
names per row in `../docs/esp_census.md`; `--check` (about 35 s) runs in
`run_tests.sh`. The method (files by content, the compile as
`mendels.compile_package`, what the source calls read from the parsed
source, the resolution order, the cost) is the script's docstring.
`test_esp_census.py` pins the MENDELS row to `mendels.py compile` (121,
17 dropped, 371 refused) and removes the stand-in `string.esp`
in-process: `string` moves from provided to missing in exactly the rows
that name it (its header has the injections, OBSERVED). Found on the way:
espc raises KeyError (not a CompileRefusal) on 17 held classes; the
census reports them as failed classes.

<!-- end verbatim -->

## The census built-ins (2026-12-31): 93 -> 76 rows

`docs/gaps.md`'s BLT-* rows (one per built-in a census application calls
that espc lacks) went from 93 to 76:

- 13 were already compiled by a goal rule of espc's, not through
  `espc.BUILTINS`, which was all the census looked at: `equal/2`,
  `less_than/2`, `increment/2`, `decrement/2`, `add/3`, `subtract/3`,
  `multiply/3`, `relative_cut/1`, `absolute_cut/1`, `cut_and_fail/0`,
  `unify/2`, and the LOWERED loops `or_string_elements/5` and
  `xor_string_elements/5`. `esp_census.py compiled_builtins` counts them;
  `test_esp_census.py Builtins` compiles each in a probe class.
- `length/3` is Kappa-II's own local predicate (four classes define it;
  SRVNODE2's kappa_server_info calls it without its copy), counted as
  `app-local` (`esp_census.py NOT_BUILTINS`, INFERENCE).
- `number_to_integer/2` (blt 6d) and `number_to_single_floating_point/2`
  (blt 6c) are the PSI-II names of rows kl0 runs (HELD-SOURCE, cil
  `cil_kl0.esp:68-69`), `set_pcb/3` is blt 94 (INFERENCE, the mnemonic
  table's stPCB): `espc.BUILTINS` and `espc.rs`; `test_espc.py
  CensusAliases`.

The other 76 need an instruction kl0 does not have.
`../docs/census_builtin_rows.tsv` gives each one's instruction from the held
mnemonic table, which `tools/gaps.py` checks. Its modes come from TR-044
App. A (PRINTED, read on the page images) or are marked INFERENCE. These
are the `kl0_opcodes.tsv` rows still to add.
Injections: `tools/injections/census_builtins.json` (5, OBSERVED).
(Later the same day 75 of them became rows: next section.)

## The census built-ins: kl0 rows (2026-12-31): 76 -> 1

75 of the 76 are `kl0_opcodes.tsv` rows now, with their kl0 handlers and
espc entries; their lines in `../docs/census_builtin_rows.tsv` are gone
(each row keeps that file's columns in its meaning and witness).
`docs/gaps.md` 711 -> 636 rows, BLT-* 76 -> 1; `cil.py compile` refuses 1
predicate of kl0##builtin (74 before).  Left: **bus_reset/0**, which no
mnemonic of the held table names (PRINTED in TR-044 A.12 p.43; the
instruction is not known: ACQUIRE).

79 rows, all INFERENCE (the opcode and the table's mnemonic HELD-SOURCE,
`asm/pu_sysinit.py --mnemonics`; the name and arity HELD-SOURCE, cil
`src/cil_kl0.esp`; the modes PRINTED, TR-044 App. A pp.39-43, or
INFERENCE, as the census rows gave them): 74 opcodes and the last-call
forms of five calls (pmi 66 EXEAPP, 68 EXEPRE, 6a EXERAI, 71 EXEM, 77
EXEOM).  The held syspsi words behind them are not run.  What each does
when run, in three kinds:

| Kind | Rows | What |
|---|---|---|
| EXECUTES | blt 38 vector_element_location, 3a second_location, 08/09/1d/26/2e the protected objects (`kl0.Protected`), 4f divide_extended, 5e/5f search_characters_forward/backward, 0f code_address and 0e module (type tests no kl0 term passes: they fail), bf halt (the run stops, cause `halt`), 8b exception_hook, b4/b5 the exception handler tables (recorded, nothing delivered), 8f/88 trace_on/off (a flag), c6 (nothing to do: no ECC), cd/ce/cf the collector's three (TM-1021 2.1, PRINTED): `psigc.py`'s heap model collects, as its memory_manager models do, with their operands (collect_free_pages(^N), collect_stack_garbage(P, ^N): INFERENCE there; 0 and nothing with no heap model); pmi f4 succeed, 65/66 apply, 67/68 predicate_call, 70/71 `$$call_method`, 76/77 `$$call_overridden_method` (owner decision 2027-01-01) | 31 |
| MODEL (`csp_machine.py`; with no model attached they refuse as blt 72 does) | blt 78/79 register / set_register (the CSP's second space: a store of what was written, a register never written refuses), 93 epcb (word 5's block + 0x40 + I, where `do_set_epcb/4` writes it; I < 0xac, `epcb_entry/5`'s check), c0/c2 area_flags / page_map_base, c7-cb the area setters, 95 set_system_register (blt 91 reads it) | 11 |
| REFUSES (cause `machine`/`built-in`: no model of that hardware) | blt a0-af the I/O built-ins (no bus), 70/71 address, physical_address, 7c/7e get/read_console, b3 trap, 96 set_system_clock, 97/98/9c the process built-ins, b0-b2/b6 the interrupt stack, ff special_function, 17/1b/1f/24/2c/3c the module built-ins; pmi 69/6a raise | 37 |

Held cells now run: pimmcsp's pmi f4 x15 (the inspectors' command loops),
blt 38 x1 (`convert_flt/2`: run in `test_kl0.py CensusRowsModel`, its
blt 73 writes the element through the location and 3fc00000 comes back as
1.5), blt bf x2 (`read_receive_buffer/2`, not run: it needs a FEP buffer
in physical memory): `csp_scan.py scan`
unnamed 20 -> 2 (blt f1, pmi 00).  The CSP boot (`test_csp_impl.py`) stops
at the same cell, blt 78 @5c9, same step count, now inside the model:
register 37fff (30000 + 7fff) never written; reading syspsi's WCS words
for that space is the boot's next step (csp_boundary.md §11 blocker 1).

- **succeed(Level)**: FGCS'84 ANGC2-2 p.5 §3.3 (PRINTED): with p at level
  4, q at 5 and s at 6, s's `succeed(4)` goes on with p's goal after q.  So
  the call at depth Level + 1 returns: kl0 walks the continuations to the
  first that resumes depth Level, cutting that call's alternatives
  (INFERENCE); a continuation with no environment on the way (a woken
  hook's) refuses.  espc: `LEVEL_CUTS`, the held form `f4 R 00 00`, and the
  clause ends there with no proceed, as every held f4 cell (the next cell
  is the next clause's).  The held f4 cells themselves are not reached by
  any run yet (the inspectors' command loops).
- **The calls** (`espc.PMI_CALLS`, `pmi_call()`): compiled as a local call,
  the arguments in A0.., `pmi OP 00 n 00` (OURS encoding: no held cell of
  these); the last call without an environment is the EXE form, with one
  the call and `f1`.  apply/2 calls a code reference with the vector's
  elements (as KWIC's OURS apply/2, which KWIC keeps: its source is
  rewritten before espc sees it); predicate_call/N any N >= 1;
  `$$call_method/3` is `Machine.refute` (cil's own source is rewritten to
  its OURS model, so cil does not reach it).
- **Not run: the held syspsi words.** The rows follow the held compiled
  cells (operand shapes, what the caller does next) and the PSI-III store
  where `csp_machine.py` already models it (word 5's blocks); the
  microcode routines at each entry (e.g. EPCB 445f, HALT 7629, SUCCD 4210,
  `ref/psi3/sysidat.py --row`) were not executed: `ref/psi3`'s harness
  runs a routine from a model pre-state, one instruction family per
  milestone, and these 74 are left for it.
- **search_characters_forward/backward**: no held source but cil's
  wrappers uses them (searched in every held archive's members); C one
  character as search_character/5's is INFERENCE (a character-set reading
  is possible; a non-integer C refuses).
- **lockstep_all, side by side with master 3872d1407** (both trees,
  native): every workload's instruction count the same but cil:session,
  131,793,391 -> 137,289,847 (+5,496,456, +4.2%; both engines identical,
  not pinned).  The cause, traced: cil's install writes one
  `inherit(kl0/builtin, '<name>/<n>')` record twice (putt + putc + putl)
  for each kl0##builtin predicate it now compiles: 71 more (`address/2`,
  `apply/2`, `area_flags/3`, ...), 426 more output calls and nothing else
  different (the two runs' standard_output_file calls, variable names
  normalised, differ only by those lines; `left to kl0.py` 642,119 in both:
  none of the new opcodes runs in the session).  The rest of the count is
  the install's SPEC work on those 71, as the previous merge's +196,070 for
  4.  test_kl0: classes loaded 14475 -> 16691 from CensusRowsModel's
  machines (its instructions 240,026 unchanged).  kappa2 DIFFERENT on the
  base tree only in its printed timing column.
- **pmi 76, owner decision 2027-01-01 ("do recommended")**: cil's order,
  `$$call_overridden_method(OD, Method, Args, Obj)` (cil_kl0.esp:519-525),
  runs: OD's method on Obj, as `OD:Method(Obj, ...)` (dispatch's `named`),
  `test_espc.py CensusRows.test_overridden_method` (q overrides p's val/3;
  the call gets p's 105 only, the plain send 6 then 105).
  `overridden_method_call/N` is not compiled to it any more: deb2.12
  output.esp:705 gives it as the goal form (Table, Name, Obj, Arg2, ...,
  Argn), which cil takes apart before the call; deb2.12's one call
  (output.esp:746) is not reached by any run (cal_esp lockstep unchanged).
  Injection `overridden_od_obj_swapped` -> test_overridden_method.
- **Owner decisions 2027-01-01, the others**: bus_reset/0 ACQUIRE until a
  source turns up; search_characters_forward/backward's C one character
  (INFERENCE, a non-integer refuses); the CSP boot stop at blt 78 stays.

`espc.rs` mirrors BUILTINS (171), succeed and PMI_CALLS (`G::PCall`);
`ref/psinative/espc_check.py`: all 50 the same.  Tests: `test_espc.py
CensusRows` (compile and run), `test_kl0.py CensusRowsModel` (the model
rows, and the held convert_flt/2), `test_esp_census.py Builtins`; injections
`tools/injections/kl0_census_rows.json` (19, OBSERVED, all caught as
documented; one per family ties a name to its opcode through
`test_builtins_are_their_rows`).  Re-pins: `test_kl0` rows 225 -> 304, `pu_sysinit`
mnemonics.kl0 (218, 179, 61, 83) -> (297, 257, 87, 111),
`test_interpreter` table 114/73 -> 184/3 (`interp_table.py --write`),
`test_csp` unnamed 20 -> 2, the boot's stop text, `loading.py` espc pin.
