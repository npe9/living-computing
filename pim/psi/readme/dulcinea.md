# dulcinea (IFS No.42): argument text generation, on PIMOS and SIMPOS together

dulcinea (`natural-lang/pimos/dulcinea.tar.Z`, ICOT 1992) writes a
Japanese text that argues for a given goal from a belief base. Its 96 KL1
modules run on PIMOS; its window interface (`dul/dul_if.esp`, six classes)
on the PSI, linked by PIMOS's string I/O. Code: `psi/dulcinea.py` on the
shared runner `psi/pimos_esp.py` ([pimos_esp.md](pimos_esp.md)); test
`psi/test_dulcinea.py`; tape `psi/pimos_esp_tapes/dulcinea.json`.

**State: RUNS-DIFFERS, by one paragraph (2026-12-27).** The session runs
to `quit`. The archive's paper `doc/nlc/nlc2.tex` prints the program's two
texts for this goal, in English translation; the generated Japanese has
every one of their sentences, in the same order and divided the same way,
and one paragraph more (below). The done bar, RUNS-MATCHES, is not met by
the word's strict meaning.

    pypy3 -I psi/dulcinea.py install PROMPT.pkl dulcinea.json     # 1,129,049,559 instructions
    pypy3 -I psi/dulcinea.py live PROMPT.pkl dulcinea.json --heap 20000000 --shots du

## The session (INSTALL, doc/manual-e, doc/nlc/nlc2.tex)

1. INSTALL: `take"install.com".` in the Listener: 96 modules, no error,
   seven packages saved.
2. `take"dulcinea.com".` loads them (`dulcinea_1_listener.png`);
   `dul::dul:demo.` opens the window Dulcinea(sports).
3. `dom(traffic).` and `gl.`: the domain and its twelve goals
   (`dulcinea_2_goals.png`).
4. `gen(1).`, the goal `must(cont=enforce(obj=two_way_lane))`: the text
   with the good parameters, the defaults, which are para0's
   (`dulcinea_3_text.png`).
5. `take("para1").` (doc/manual-e 8, "for bad text structure") and
   `gen(1).` again (`dulcinea_4_text_bad.png`); `quit.` 316 exchanges,
   234,441,405 instructions (recorded again 2026-12-27: its two `add_items`
   messages, which hold `=`, are read since a buffer with no operator pool
   reads with the system's operators, MENDELS's step; before, both failed and
   the program's menus stayed empty. No other packet changed).

## Against the printed texts

test_good and test_bad hold nine and ten pairs, a printed English sentence
and the generated Japanese one (the pairing is a reading, OURS). The bad
text shows each fault the paper names: the Midosuji example broken in two,
the two causal relations in reverse order, the example before its rule.

- **One paragraph more, in both**: 「逆行レーンを実施すれば進入車が危険
  なように見えるけれど，標識を立てる進入車は逆行レーンを実施しても危険で
  ない．」 (entering cars, and the road signs that answer the danger). Its
  two rules are in the held `Bel/traffic.bel`, and in fgcs.tex's list of
  beliefs too; why the papers' texts lack it is not known.
- `doc/fgcs92/fgcs.tex` prints a Japanese text for the same goal, shorter
  and in other words. It is another version's: it says 変化 and 減少 where
  the held term table can only give 変わる and 減る (test_other_paper).

## What was missing

In the model (`ref/pimm/pimm.py`, `ref/pimm/ref_merger_wait.py`): a
merger's input unified with a variable goals wait on, the same as a list's
tail, and a merger's output already bound. All three were refused. They
follow VPIM (HELD-SOURCE `f_reduce_merger_unify.psl.c`); that the PIM/m
firmware does the same is INFERENCE.

In the runner:

| what | label |
|---|---|
| `HEAP_INSURANCE` 4,000,000: the sweep's "heap full" stop | OURS |
| the FEP node name and `..` in the paths install.com writes | OURS |
| install.com's `take"Compile" ; dfp(soc2).` put in the order it means: this Listener runs a taken file after the rest of the line that takes it, and soc2 would be compiled into the package bel | OURS |
| `pmacs_window` and `standard_io_buffer` `set_max_depth/2`, `set_max_length/2` | INTERPOLATED |

Not run: the menus (`arg_mode` and the rest; the commands typed do the
same), the other domains, the X window interface.
