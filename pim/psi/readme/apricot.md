# APRICOT/0 on its manual's examples

APRICOT/0 (ICOT's fifth laboratory, 1989) is a hypothetical reasoning system: an
ATMS and a rule engine on a Rete-like network, in ESP on SIMPOS.

- **The program is HELD, whole.** It is inside KNOV (IFS No.21, `src/system/`).
  TM-676 PDF p20 lists 22 files to catalogue; all 22 are there, with the
  manual's two ATMS examples (`testp.esp`, `example1.esp`). KNOV's README names
  only the 14 that KNOV uses. This closes the check `named_not_held.md` left open.
- All 24 classes compile with no refusal, and the system starts from the system
  menu with the login item the manual prints.

    python3 -I psi/apricot.py testp | example1 | meeting | schedule [--debug] [--png DIR]
    python3 -I psi/test_apricot.py          6 tests, about 45 s

## The printed results (TM-676, read on the image)

| Example | Printed | Our run |
|---|---|---|
| 2, pairs (PDF p8) | two solutions | the same two, in the same order |
| 1 (p7), format Fig. 5 (p6) | the display's format; no result printed | the format; `e` has `[1][6]`, then `[1]` once c, d contradict |
| Fig. 9's rules, network (Fig. 10, p13) | 17 environments and their nodes | the same |
| trace (Fig. 14, p19) | two entries in full | both, with `no schedule` |
| result (Fig. 15, p19) | two meetings IN, none OUT | the same, in the same order, with `schedule` |

The manual does not say which strategy its figures used. Fig. 14 matches `no
schedule` and Fig. 15 matches `schedule` (OBSERVED). One name differs: Fig. 10 has
`#会議室空き` where Fig. 9's own rule, and our run, have `空き会議室`.

## What the program needed

1. `standard_input_file` has a slot `parsing_op_pool`, there from the start
   (HELD use, `trans.esp`:27). `kl0.py` `input_pool` reads with it.
2. `::(ID, ...)` is one functor: the ESP lexer read two colons (`trans.esp`:172).
   DESQ's `compt.esp` has the only other case in the held archives.
3. `temporary_multiple_select_menu` answers a list (`ap.esp`:291-331,
   Kappa-II `FMP.ESP`, ICOTEXT `imi_main.esp`); it gave one item.
4. Two switches of `pmacs_window`, set for this session only. `line_first`: putl/2
   begins a line. The program writes `<Label>:` with putl/2 and the value with putt/2,
   and Fig. 5, 14 and 15 print them on one line. `font_refit`: the window keeps its
   size in dots.

`line_first` now has two independent printed witnesses, EUODHILOS (TR-886) and
this one: see the owner question in `docs/trtm_findings_2026-12-28.md`.

## Open

- `remove`, `scroll`, Fig. 11's added rules and Fig. 12's network are not driven.
- The top menu's title reads `APRICOT`: our menu is as wide as its items.
- The pattern question of Fig. 15 is answered by listing everything: the drive
  types no kanji.
