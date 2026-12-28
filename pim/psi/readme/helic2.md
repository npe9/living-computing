# `psi/`: HELIC-II (IFS No.54) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). HELIC-II is
ICOT's legal reasoning system: a rule-based engine (the statutes) and a
case-based one (precedents) in KL1, with displays in ESP. Archive
`docs/nonlocal/ifs/exper-apps/pimos/helic2.tar.Z`, damaged: 390 of the 590
files its README lists are not in it. The run: `../helic2.py` on
`../app_link.py`; the SIMPOS pieces it lacked `../helic2_simpos.py`; the tapes
`../app_tapes/helic2*`; the test `../test_helic2.py`.

**State: the English system runs its session to the end; RUNS-DIFFERS in the
one number held.** `legal:go` on `accident1`, the case the archive's paper
(`LEGAL>DOC>paper`) calls Mary's: a mother leaves her baby in the street, a
driver takes him, has an accident and leaves him there, and he freezes.

| | the paper | here |
|---|---|---|
| inference trees | 12 | 13: 13 crimes, one tree each, in 8 models |

The paper's case is an earlier version (its driver is Jim, here Bill; its
cases and rules are "about 30" and "about 20"), and it does not say how it
counts. The 8 models are the three causations a precedent can deny, both ways:

| crime | models of 8 |
|---|---|
| Mary: aggravated and simple abandonment | 8 |
| Mary: the same resulting in death | 4 |
| Bill: aggravated and simple abandonment | 8 |
| Bill: the same resulting in death; death by negligence, leaving him | 4 |
| Bill: injury and death by negligence, also in the performance of work, the accident | 8 |

The session: the models by their crimes, a model's conclusions, the tree of
Mary's aggravated abandonment resulting in death scrolled to its leaves, a
statute explained ("Therefore, Mary's action [desert1] is an abandonment."),
a precedent explained ("Jane deserted Ken. Mary deserted Tom in the same
way."), every menu left, the Listener's prompt.

![the tree and a precedent](../../docs/simpos/screens/helic2_5_case.png)

## The missing files

**IFS No.100, "new HELIC-II", recovers none of them** (CHECKED 2026-12-27): it
is another program, for UNIX and KLIC, and shares no source file with this one.

| of the 390 | |
|---|---|
| build products: 9 of 18 **made again** | what `COM>load_all_eng.com` loads, by the archive's own `COM>*.com` from its own source |
| 25 Japanese rule files (`.pkl1`) | held after all, under English names |
| rule sources (`.rbr`, `.ks`) 104 | not needed: their translations are held |
| the translators from them (`TRANS>*.esp`) 37 | lost |
| drawings of the cases (`IF>DRAW`) 82 | lost |
| more cases, accidents 2 and 3, dummies, notes | lost |

RECONSTRUCTED, in `helic2.py install`: `plib.sav` (damaged in the archive) from
PIMOS's held `src_util/plib`; `lib.exe` and `legal_eng.exe`, which no command
file makes. INFERENCE: `lib.exe` is `io` and `library`, because it is loaded
just before `cbr_eng.exe`, which does not load without `io`; `legal_eng.exe`
is `top_eng.kl1`'s module `legal`.

## Stops

- **The `cbr` display, the program's default**, stops at its first packets: it
  asks for the directory `IF>DRAW>accident1`, the drawings of the case, which
  are lost. The session uses `legal`, the displays of the trees.
- **The Japanese system is not built.** `make_rbr.com` cannot unload its rules
  (OBSERVED): its list names a module 保護義務, and the archive's is now called
  保護責任 (`responsibleForProtection.pkl1`). That one name is likely all it
  needs (INFERENCE, not tried); its case engine's dictionary, `dict.kl1`, was
  still compiling when the heap was full in one try.
- **The wording of one sentence** is OURS: `cbrtrans.esp` picks "in the same
  way" by `hash/2`, and the PSI's hash function is lost.

## What it needed

- **kl0, a cut in a method** also drops the same method of the classes above
  (`docs/simpos/layers/ESP.md` "Cut"). Without it the tree was drawn three
  times, without its root. A switch of this program's (`method_cut`) until
  2026-12-27; now every program's (`kl0.METHOD_CUT`, `gog_esp.md` "The cut of
  a primary").
- **espc and kl0, `:Class:m(Obj, ..)`**: the method of a named class.
- **The emulators' heap limit** (OURS): a string of 65,535 characters copied
  across it asks for a collection and no longer ends the run.
- **SIMPOS** (`helic2_simpos.py`, INFERENCE from the program's calls):
  `standard_temporary_scrolling_menu`, `with_mouse_scroll`, font `get_size/5`,
  `get_character_font/2`, `quote_atom/1`.

## Running it

    python3 psi/helic2.py install SNAP DIR      # 1 minute: the build products
    python3 psi/helic2.py reason SNAP DIR       # the engines alone, the models
    python3 psi/helic2.py live SNAP --sav DIR --record TAPE
    python3 psi/helic2.py replay psi/app_tapes/helic2.json
    python3 psi/test_helic2.py                  # 20 s, no checkpoint
    python3 tools/inject_run.py tools/injections/helic2.json

`SNAP` is `ref/native`'s export of the PIMOS checkpoint (`../../MULTICORE.md`).
The live run is 2,811,101,954 instructions on one PE, 57 s; the program asks
for 64 PEs and is given 1.

## Fonts: the output window's Japanese (2026-12-27, the cloud/integrate-1 merge)

The English demo gives the output window tiny_7 (held LWindows.esp:61-66),
and the held English case base and cbrtrans.esp write Japanese into it
(theory= 因果関係条件説; the causation sentence). tiny_7 holds no kana or
kanji: 36 codes were boxes (the suite's font sweep). They are drawn from
kanji_7.font, Misaki Gothic at tiny_7's height (OURS-SUBSTITUTE,
`psi/fonts/README.md` "kanji_7.font"); `helic2_5_case.png` re-rendered.
