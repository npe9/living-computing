# LTB 1.1's LAX and SAX (TM-756) against ICOTEXT's stand-ins (2026-12-29)

Source: **TM-756**, 「LTB 操作説明書」 (LTB 1.1, ICOT 第二研究室, 平成元年3月31日),
469 pages, image only. Disk-only, at `nonlocal/lit/trtm/tm0756.pdf`
(`docs/nonlocal/LIT_MANIFEST.md`). Found by the TM sweep
(`docs/trtm_sweep_TM_2026-12-28.md`, finding 4). It held owner decision 4 of
2026-12-27, ICOTEXT's LAX/SAX (`docs/literature_review_2026-12-27.md` §5
item 4).

Pages are cited as **PDF p. N** with the printed page beside it. The LAX
part's printed page is PDF − 146 (LAX p. 105 = PDF p. 251). The SAX part's
is PDF − 290 (SAX p. 51 = PDF p. 341). **READ** means the page image was
read. **OCR** means `tesseract -l jpn+eng` text only (200 dpi; re-make it
with `pdftoppm -r 200 -f N -l N | tesseract - - -l jpn+eng`). Code and tests
rest on READ pages only.

## 1. What the volume is

| part | PDF pages | content | status |
|---|---|---|---|
| LAX title, contents | 142-146 | 「LTB 操作説明書 — LAX 編 — (LTB1.1 版)」; contents p. 144 | READ (142, 144) |
| LAX ch. 1 概要 | 147-152 | LAX = "Logic based morphological and semantic Analyzer for saX". The translator makes the dictionary into a program that runs deterministically as a layered stream, with a sequential version for this release. There are two phases: morphological analysis (every candidate from the dictionary, then the possible sequences), then meaning construction (a word whose construction fails is discarded). The result is SAX's input (p. 148; Fig. 1.1 "SAX 呼出しデータ") | OCR |
| LAX ch. 2 操作方法 | 153-250 | The window tools: top window, dictionary editor, inspector, pretty-printer, sentence selector, the messages | OCR (figure list p. 145-146) |
| LAX ch. 3 文法 | 251-280 | 3.1 dictionary files and the dictionary language (pp. 252-257); 3.2 bunsetsu construction, Morioka's word-base grammar (pp. 258-280) | READ 252-257; OCR 258-280 |
| LAX indexes | 281-284 | Japanese index and English index | READ 284 |
| SAX title, contents | 285-290 | 「— SAX 編 — (LTB1.1 版)」 | OCR |
| SAX ch. 1 概要 | 291-292 | SAX parses by a user grammar; its input is LAX's morphological result or typed words (p. 291) | READ 291 |
| SAX ch. 2 操作方法 | 293-336 | The top and execution windows, tree browser, tracer, visual debugger, commands, messages | READ 302, 305; OCR the rest |
| SAX ch. 3 ユーザインターフェース | 337-350 | `sax_translater` (`translate/6`, `translate_with_window/6`), `sax_starter` (`parse/6`, `parse/7`, `parse_no_eval/6`), the tree browser | READ 340-341; OCR 337-339, 342-350 |
| SAX ch. 4 文法作成 | 351-359 | The grammar language (DCG with extensions), the parsing method, delayed conditions, preference, CIL, options | READ 357; OCR 351-356, 358-359 |
| SAX index | 363-364 | | READ 364 |
| CIL | ~50-141 | Not read. Noted for a later step (p. 134, 「CIL-BUILTIN のメソッド」, sweep) | — |

## 2. The interfaces the manual prints

### LAX: dictionary files (PDF p. 252, LAX p. 106, READ)
- A dictionary is three files: the **source** (`SOURCE`, `.lax`, written in
  Pmacs), the **intermediate** (`MDIF`, `.imf`, what the editor and the
  interpreter-mode inspector use) and the **object** (`OBJECT`, `.obj`, ESP
  source, split into the number of classes `classes(N)` gives, compiled for
  compiler mode).
- The path is `LAX>directory>dictionary-name.extension`. The user gives
  only the dictionary name. The logical path `LAX` is set when LAX is
  installed.

### LAX: the dictionary language (PDF pp. 253-257, LAX pp. 107-111, READ)
- A type-3 grammar, shaped for Morioka's grammar. BNF:
  `宣言部 begin(spec). 定義部 end(spec).`. The declarations are
  `conn_matrix([..])`, `classes(1|2|..|256)`, `word_length(N)`,
  `category_length(N)`, `feature_length(N)` and `feature_number(32k ≤ 224)`,
  plus at most one `include("file")`, whose file is
  `begin(include). .. end(include).`.
- Entries are grouped by category, `begin(Cat). .. end(Cat).`. The category
  is only a label for the editor: the left connection features do the
  categorising (p. 109).
- Entry: `表層(トークン) :: Matrix_F1([..]) && [Matrix_B1([..]), ..] $$ [[変数宣言部], 述語呼び出し部].`
  (p. 110). The token may be left out when it equals the surface. `$$` and
  what follows can be left out when only segmenting.
- `same`, in three cases (p. 109): `X :: same.` copies all of the entry
  before, its meaning part too. `X :: .. && .. $$ same.` copies the meaning
  part. `X :: same $$ [[..],..].` copies the connections.
- Reserved words of the meaning part (p. 111): `in(In)` is the data from
  the left morpheme. `out(Out)` passes data right, and at a word's end
  gives the word's meaning. `morph(Tok,Cat)`, `lfea(Mat,Fea)`,
  `rfea(Mat,Fea)`. The calls must be deterministic: a failure abandons that
  word's meaning (p. 109).
- **The end matrix** (p. 108-109). It is built in and marks word or
  sentence boundaries. The sentence ends are virtual entries,
  `<文頭> :: don't care && [end([文節,文頭])] $$ [[out(_)]].` and
  `<文末> :: end([文節,文末]) && don't care $$ [[in(SAX),out(SAX)]].`.
  Morphemes joined through `end` are separate words.
- **Connection** (p. 110). Two morphemes connect when the follower's left
  matrix is among the preceder's right matrices, with one feature in
  common. Left and right sets are a single set, so the test is membership
  of the left feature in the right set (p. 109).
- **The left set's order** (pp. 110-111). A left set of several matrices
  is tried from its first. The first that connects wins and the rest are
  dropped. Example: written plainly, "123" gives 2^(N−1) readings; with
  `1 :: [合成([数字]), end([文節])] [合成([数字]), end([文節])].` it gives
  only 1・2・3. (The printed examples lack the `&&` the general form has:
  a typesetting slip.)
- **SAX input data** (p. 111). At a word's end, `out` binds
  `Out = [lex_word([Data])]`, or several `lex_word` when one phrase has
  several readings.

### SAX (READ unless marked)
- Input is LAX's morphological result or typed words (PDF p. 291, SAX
  p. 1). In the execution window, 文解析 → `lax` reads a "goal sequence"
  through the LAX interface (PDF p. 301, SAX p. 11, OCR).
- `sax_starter :parse(Class, Exe, Input, Info, ^Out, ^Time)` (PDF
  pp. 340-341, SAX pp. 50-51). Exe is the parser class the translator made,
  "class or instance". Input is a list of atoms. Info is CIL variable
  information. Time is milliseconds. **Out** is a list with one element per
  parse. Each element is a 4-element stack vector
  `{構文木情報, 引数情報, 遅延補強項, 優先得点}`: an n-ary tree list; the top
  node's argument list; the delayed conditions, as an n-ary tree list;
  `[top node's score − begin's score]`. `parse/7` adds LC_Mode
  (`tdlr | tdrl | bulr | burl`, the order the delayed conditions are
  evaluated in). `parse_no_eval/6` does not evaluate them (OCR, p. 341-342).
- The tree as the execution window lists it: `[2:s, [[9:np, ..], [3:vp, ..]]]`,
  rule number:category (PDF p. 305, Fig. 2.18, READ).
- `sax_translater :translate(Class, F_Path, F_Name, C_Name, O_List, ^C_List)`
  turns a grammar file into ESP (or Prolog). Its options are `language`,
  `esp_source`, `debug`, `tree`, `preference`, `cil`, `cil_ec_compile`,
  `cil_ec_interpret`, `translate_mode` and `menu` (PDF pp. 338-340, OCR).
- **The method** (PDF pp. 351-353, SAX pp. 61-63, OCR). SAX's grammar is
  DCG with extensions. Parsing is bottom-up from the left corner, trying
  every rule whose right side starts with the completed category at once
  ("横型", Fig. 4.4). Shared subtrees share variables, so rules must not bind
  right-side variables. Parsing is deterministic: an extra condition is
  evaluated once and never re-tried. No extra condition may stand first on
  a right side.
- Delayed conditions come after `&`, run after parsing (p. 356). Preference
  (pp. 356-358, READ 357): a joining score is written after `::` on a
  category, and a subtree score after `&&`. The default is the sum of the
  subtrees'. `next_pos` is the right-hand word's part of speech, "SAX's
  input being usually LAX's output".
- Printed sessions: "he saw the man with the telescope" gives 4 parses in
  26 ms (Fig. 2.12, OCR). "who is that girl" gives 「** 解析できません」
  (Fig. 2.13, READ). The tree windows and the tracer (Figs. 2.14-2.59) and
  the grammars of Figs. 4.1, 4.10 are also printed.

## 3. Our stand-ins, method by method

| stand-in (`psi/standin/icotext/`) | the manual | result |
|---|---|---|
| `lax##laxinf` get_lex_obj/3, get_sem_obj/3, lexs/3, sems/3 | LAX prints **no** user-program interface: contents PDF p. 144 and English index p. 284 (READ) list only the windows and the dictionary language. ICOTEXT's laxinf is a later class | stays INFERENCE (its callers); the negative is noted in the file |
| `laxsys##imf_dictionary` open/3 | The user names only the dictionary; the MDIF directory is fixed (p. 252) | **RECONSTRUCTED-FROM-MANUAL** (README 5's directory argument dropped) |
| imf_dictionary end_lcg / top_rcg | `<文頭>`, `<文末>` as printed (p. 255) | HELD (trans.esp) and now PRINTED as well |
| imf_dictionary get_match_cgbits/4: matrices in the left set's order | Connection and the left set's order (pp. 256-257) | **RECONSTRUCTED-FROM-MANUAL**; test `Manual.test_digits_left_set_order` |
| `icotext_lax.items()` `same` | The three printed cases (p. 255) | PRINTED (was "INFERENCE: every use reads so"); test `test_same_three_cases` |
| translate(): `classes(64)` | classes is a power of two ≤ 256, 800-1000 entries a class (p. 254) | agrees (source.lax's own value) |
| `sax##lax_sax` conv/3 | LAX's SAX data is `[lex_word([Data])..]` (p. 257); the step to SAX is not printed | stays INFERENCE. "keeps the first" is moot: the held `sax_data_conv.esp` lex_word/4 builds exactly one lex_word |
| `sax##sax_starter` parse/4, result vector | Out's 4-vector (p. 341) | **changed**: slot 1 is now a tree list `[sentence, [[N, Subtrees]]]` (was the atom `sentence`); slot 4 is `[0]` (was a count). Slot 2 `[Phrases, Relations]` agrees with kkr_data_make, the only reader. Test `test_parse_out_vector` |
| sax_starter arity | parse/6, /7 (1989) against ICOTEXT's held parse/4 (1991-92) | **version difference**: held caller kept |
| sax_starter search | SAX is bottom-up, parallel and deterministic (pp. 351-353) | **CONTRADICTION in method**: ours is a backtracking left-to-right search. A grammar without side effects accepts the same structures; the order of results may differ. Not changed (owner question 1) |
| sax_starter strict-then-loose passes | SAX ranks parses by preference rules (pp. 356-358) | OURS stays. The manual's mechanism for "prefer a frame that fits" would be a preference score (owner question 2) |
| `saxobj##rdg_v26_4` | A SAX grammar is a DCG file translated into a parser class (pp. 337-339, 351). INSTALL's `rdg_v23.dcg` is such a file | stays OURS: the grammar is not in the manual. Its `:depend/8`/`:topic/2` interface is ours, not a translated parser's |

**Contradictions found: none in a format.** Two are differences of version or
method: the parse arity, and SAX's deterministic bottom-up method against
our backtracking search. ICOTEXT's `lex_word([H, Features])` has two
elements where the manual's `lex_word([Data])` has one. That comes from
ICOTEXT's own source.lax rules, which are held.

## 4. Oracles

- **Used (RUNS-MATCHES PRINTED):** "123" with both printed dictionaries,
  run through the held IFS 37 lex_interpreter on our imf_dictionary
  (test_icotext_lax.py `Manual`): four readings, then one.
- **Waiting (no DCG translator here):** the SAX English sessions (4 parses
  of "he saw the man with the telescope", Fig. 2.12; the tree list of
  Fig. 2.18; "who is that girl" fails) and the grammars of Figs. 4.1 and
  4.10. They need `sax_translater` and a SAX parser rebuilt from §4.1,
  which is a separate milestone.
- **Not an oracle for ICOTEXT:** the LAX inspector session (PDF pp. 217-224,
  「人間が、この地球の上で生き続けていくためには…」) uses the dictionary
  `sizen`. Neither IFS 37 (`SOURCE/sample/sample.lax` only) nor IFS 46 holds
  it, so a run on source.lax would prove nothing.

## 5. Injections (OBSERVED 2026-12-29, `tools/injections/icotext_lax.json`)

| injection | failed |
|---|---|
| `left_set_order_reversed` (imf_dictionary match/3 builds the list last-first) | test_digits_left_set_order, test_attachments, test_every_sample_sentence, test_sentence_after_sentence. The order matters for ICOTEXT's own dictionary too |
| `same_connections_case_lost` (`X :: same $$ ..` keeps the old rule) | test_same_three_cases and 8 of the dictionary's tests |
| `out_score_not_a_list` | test_parse_out_vector |
| `out_tree_flat` | test_parse_out_vector |

## 6. Later

- CIL (PDF ~50-141): CIL's hooks in ICOTEXT and LTB are OURS. Read that
  part next.
- A SAX rebuilt from §4.1 (translator and bottom-up parser) would turn the
  English sessions into tests. Then a DCG form of the RDG could replace
  `rdg_v26_4`'s OURS interface. See owner question 1.

## 7. Owner questions

1. **SAX's method.** The manual prints SAX's algorithm: bottom-up left
   corner, all rules at once, deterministic. It does not print ICOTEXT's
   grammar. One option rebuilds SAX (the translator and the parser) from
   PDF pp. 337-359 and writes the RDG as a DCG. That would make the English
   sessions tests, but the grammar would still be OURS. The other keeps
   today's search, whose results agree for this side-effect-free grammar.
   Recommended: keep it for ICOTEXT now, and rebuild SAX as its own
   milestone only if another held program needs SAX.
2. **Strict, then loose.** Our grammar prefers structures whose cases fit a
   frame by searching twice. In SAX that would be a preference score.
   Recommended: keep the two passes (they behave the same) and record the
   correspondence, which this file does.
