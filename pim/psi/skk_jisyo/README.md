# SKK-JISYO: Pmacs's kana-kanji dictionary (OURS-SUBSTITUTE, GPL)

SIMPOS's kana-kanji dictionary is lost. The conversion sat in SIMPOS's
keyboard handler (IPSJ 114007 §4), which is not held, and nothing held
contains a dictionary of it (`docs/simpos/subsystems/pmacs.md` §9.1).
The owner decided on 2026-12-12 that the dictionary would be SKK-JISYO,
which is GPL, committed with its licence and its source
(`pim/tools/agent_rules.md` "Sources and the public repo").

The files here are read as data only. `psi/kana_kanji.py` converts them
into the dictionary file that a run places in the PSI's file system, at
`>sys>dictionary>skk_jisyo.dic` (OURS path). The converter's docstring
gives its rules. The Pmacs stand-in reads that file
(`psi/standin/kana_kanji_dictionary.esp`).

## The files

| file | bytes | sha256 |
|---|---|---|
| `SKK-JISYO.M` | 144,468 | <!-- SKK-JISYO.M --> `b7758c1d8f89ee3dd98a059542ac5c4db076a818c64cc0bec13ad92a71ba925f` |
| `SKK-JISYO.L` | 4,489,815 | <!-- SKK-JISYO.L --> `c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40` |
| `COPYING` | 17,984 | `edaef632cbb643e4e7a221717a6c441a4c1a7c918e6e4d56debc3d8739b233f6` |

- **Source.** The official SKK dictionary repository,
  https://github.com/skk-dev/dict (its README points to
  https://skk-dev.github.io/dict/ for the distribution files). Both files
  were fetched on 2026-12-12 from commit
  `0a164e6b990c5eb5b59eb7d8789f08865dc2f644` (committed
  2026-04-11T20:18:59Z), as
  `https://raw.githubusercontent.com/skk-dev/dict/<commit>/SKK-JISYO.M`
  and `.../SKK-JISYO.L`. They are unchanged, still in EUC-JP.
- **Version.** The repository does not tag releases, so the version is that
  commit. The files' own headers give: M, "Copyright (C) 1988-1995,
  1999-2001, 2003, 2004 Masahiko Sato ... SKK Development Team"; L,
  "Copyright (C) 1988-1995, 1997, 1999-2014 ... SKK Development Team".
- **Licence.** Both headers say (verbatim from L; M's wording is the same
  in substance): "This dictionary is free software; you can redistribute
  it and/or modify it under the terms of the GNU General Public License as
  published by the Free Software Foundation; either version 2, or (at your
  option) any later version. This dictionary is distributed in the hope
  that it will be useful, but WITHOUT ANY WARRANTY; without even the
  implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
  See the GNU General Public License for more details."
- **COPYING.** The repository holds no licence file. The headers refer to
  "the file COPYING", so the GNU GPL version 2 text is placed here as
  `COPYING`. It was fetched on 2026-12-12 from
  https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt and is unchanged.
  The headers carry the notices, and they stay attached because the files
  are unchanged.

## The dictionary file made from them

`python3 -I psi/kana_kanji.py stats` prints these numbers, and
`python3 -I psi/kana_kanji.py check` compares them with this table (it is
run by `psi/test_pmacs_kanji.py`):

| | |
|---|---|
| readings (hiragana okuri-nasi entries of M and L, merged) | <!-- readings --> `131692` |
| candidates | <!-- candidates --> `180355` |
| candidates dropped as Lisp forms | <!-- lisp_dropped --> `3` |
| candidates dropped because the window's font ladder lacks one of their codes | <!-- undrawable_dropped --> `750` |
| 16-bit words in the file | <!-- words --> `1850129` |
| sha256 of the file's bytes (the words high byte first) | <!-- sha256 --> `d1a44f27382eddf8ed00bbcb29abfdbec0c112275b6eb0d45c472aae6a3e82e9` |

For じんこう the candidates come out as 人工, 人口, 沈香, 人皇, 樒, 櫁, 塵垢.
M's list comes first (人工), and L adds the rest in its own order. The
conversion then offers the reading itself last. The museum video shows
`0. 人工 1. 人口 2. じんこう` (simpos.wmv@112). The first two agree with
it. The video's dictionary had no third kanji candidate, while SKK-JISYO
has five more, so じんこう comes ninth here, not third.
