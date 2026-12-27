# The FGHC system (RCN-fghc_system), rebuilt from TM-177

Built 2026-12-27. This is Miyazaki's interpreter for Flat GHC, written in
ESP for the PSI (June 1986, version 1.33). No source is held. Every body
is OURS, written to **TM-177** (宮崎敏彦, *FGHCシステム使用手引き*,
`docs/nonlocal/lit/trtm/tm0177.pdf`, 18 PDF pages, in git, read on the
page images). Page numbers here are the printed ones; the PDF page is one
more.

- Program: `psi/fghc/*.esp` (16 files, named after the guide's own file
  list, p14); examples `psi/fghc/tests/`
- Driver: `psi/fghc.py`; test: `psi/test_fghc.py` (23 tests, about 7 s)
- Injections: `tools/injections/fghc.json` (16 of 16 caught)
- Screens: `docs/simpos/screens/fghc_*.png`

## Verdict

**RUNS-MATCHES against the printed session and windows of appendix 3
(p12), except the times.**

| Oracle | Result |
|---|---|
| standard-I/O window: `element({1,2,3}, 1, E).`, `test2@nrev([1,2,3], X).`, `test2@nrev(X, Y).` | line for line, blank lines included; `N msec` differs |
| Compiler window: Consult of test2 | line for line; the 13 predicates in the printed order |
| FGHC Menu | the six items in order |
| p2 (4) `p(X,a)` and p2 (7) `X=Y, p(X,Y)` | both deadlock, as printed |
| p5 merge, p6 macros | as printed |
| random `nrev` and `sift` goals | equal to Python's answers (DERIVED) |

**FINDING.** The guide says appendix 2 holds a program example (p10), but
the held copy goes from appendix 1 (p11) to appendix 3 (p12). So `test2`
is OURS, written to the 13 names and arities in the Compiler window.
`bench.ghc` and `path.ghc` (p14) are names only.

## How it runs

`python3 -I psi/fghc.py run [--png DIR]` does what p6-7 say:

1. The Librarian's Execute runs `fxd("MAKEFGHC.COM")`.
2. `FGHC` is chosen from the system menu (the item's text and place are
   OURS), or `:go(#fghc_system).` is typed in the debugger.
3. One click in standard-I/O opens the FGHC Menu; `Consult` asks for a
   file.
4. Goals are typed after `:- ` as `module@goal.`

`python3 -I psi/fghc.py solve test2 'test2@primes.'` runs goals without
the screens.

## What is reconstructed, by label

RECONSTRUCTED-FROM-MANUAL, with the page:

- **The language** (p2): built-ins only in guards; passive part left to
  right, stopping at a suspension; clauses top to bottom; failure when all
  fail; deadlock only when all goals are suspended; unifications of the
  body right after commitment.
- **All 27 user built-ins** of appendix 1 (p11), and the I/O streams
  (p5): window, user and file, with every message listed.
- **Macros** (p5-6), modules, `public`, `op` (p10), and the operators of
  appendix 4 (p13).
- **`modules`, `listing/1`, `listing/3`** (p7), line reuse with `^x ^p ^n
  ^u ^w` (p7), the State window (p8), the tracer and its twelve leash
  commands (p8-9), the Spy window (p12), and the algorithmic debugger's
  three questions (p9-10, p16-17).

INFERENCE:

- The State window's defaults are the values its figure shows, except the
  mode, because the figure's session shows no trace.
- A trace line's layout: the ports' names are printed, a line is not.
- What Reset and Expunge do; what Style Check checks (from the file name
  `VARCHK.ESP`); how the algorithmic debugger searches.
- `write` waits for its term's first level, `write_chars` for its list.
- `reduce/2` gives the body as a conjunction, `true` when empty.
- `^p` goes to the line before and `^n` to the one after. The guide
  prints the same sentence for both (FINDING).

OURS: the goal queue's mark that has suspended goals looked at; the words
of messages the guide does not print; `halt.`; the milliseconds, which
are kl0's instructions divided by 300, an estimate not to be compared
with the guide's.

## Limits

- **Compile makes no faster code.** A compiled module cannot be traced or
  reduced, as p7 says, but it runs on the same interpreter. The guide's
  line `Running ESP compiler` is written, and no ESP is compiled.
- `^c` during a run (p7) does not stop it: the stand-in SIMPOS gives keys
  to a program only when it waits. `a` at a leash prompt does abort.
- `^s` and `^q` (scrolling), `(Developer)`, `library` and the 13 internal
  built-ins marked `*` (p11) are not built; the guide describes none of
  them.
- Saving a module with the Librarian by its module name (p7) is not
  built: a module here is not an ESP class.
- `-fghc-.log` is written when logging is turned off or the system ends,
  not as it goes.
