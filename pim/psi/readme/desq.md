# `psi/`: DESQ and CONSORT (IFS No.64, No.63) on PIMOS and SIMPOS together (2026-12-27)

Part of `psi/`; the index is [`../README.md`](../README.md). DESQ is ICOT's
design support system by qualitative reasoning: given a circuit with one
part's value open, it finds the values with which each state of the circuit
is possible. Its Reasoner is ESP; its constraint solver, in KL1, is CONSORT,
also released alone. Archives
`docs/nonlocal/ifs/exper-apps/pimos/desq.tar.Z` and `consort.tar.Z`.

| file | what |
|---|---|
| `../desq.py`, `../app_tapes/desq.json`, `../test_desq.py` | INSTALL's session on the held example |
| `../desq_circuit.py` | the same circuit solved without DESQ (OURS) |
| `../consort.py`, `../app_tapes/consort.json`, `../test_consort.py` | the solver alone, asked from a file |

**State: both done, RUNS-NO-ORACLE.** No held document prints a result. The
check is OURS and independent: `desq_circuit.py` writes the example's
equations again and solves them directly.

INSTALL's session (2.3, 2.4) runs to its end, both sides: the translator
turns `esp/example/dtl.exm` into the class `rule`, the class is compiled,
the Reasoner asks the solver 511 questions, `QUPRAS V2 End`, the Listener's
prompt. 1,461,541,275 PIMOS instructions.

The example is a diode-transistor gate; its base resistor RB is open. DESQ
finds 8 possible states of 12. The direct solution finds the same 8 and,
for each, the same least and most RB to DESQ's seven digits:

| input diode | base diodes | transistor | RB, DESQ (ohm) | RB, direct |
|---|---|---|---|---|
| on | on | saturated | 486.1608 and up | 486.1607 |
| on | on | on | 482.7586 and up | 482.7586 |
| on | on | off | below 233,566.7 | 233,566.7 |
| on | off | on | above 100,000 | 100,000 |
| on | off | off | below 233,566.7 | 233,566.7 |
| off | on | saturated | 460.9042 and up | 460.9042 |
| off | on | on | 457.8156 to 488.5325 | 457.8156 to 488.5325 |
| off | on | off | below 484.0951 | 484.0951 |

The input voltage's ranges are the exact ones or wider (the solver bounds a
product from outside).

CONSORT's KL1 files are DESQ's, byte for byte, so that session runs it
whole. `consort.py` is its other entry, `start(FileName,new,Time)`, with
questions of OURS (x + y = 10, p = x y, x >= 1, p >= 21): the ranges narrow
and contain the exact ones; `evaluate` answers success, fail and suspend
where it should.

## What it needed

- **`espc`: a comparison written as data is macro-developed.** FINDING.
  PRINTED (ESP manual, program-e.tex:7739-7755): `q(X = Y)` in a body
  develops to `q(unify(X,Y))`; `` `(X = Y) `` keeps the operator. `espc`
  kept the operator always. DESQ depends on it: `henk.esp` get_op/4 takes
  its conditions as `not_less_than(X,Y)`, `less_than(X,Y)`. Without it
  every evaluation failed and the Reasoner split states for ever. 8 of the
  census's 41 programs write one; the held compiled templates have none, so
  they neither support nor contradict it; the tests of those programs that
  have one pass unchanged.
- `espc` and its reader (46 refused, 4 clauses dropped, 995 predicates with
  their callers; now 0): a quoted infix operator (`Data '=..' L`), a symbol
  run as an argument (`:=:,`), floats with an exponent (`1.0e-5`), a
  variable never bound before a built-in uses it, and the filler cell
  0x7E7E.
- Reading terms: a float `4.861608E+2` and the infix `#` of `32#{...}`
  (`psi/esp_reader.py`); a buffer's system operators (`linked_simpos.py`).
- `standard_io_window` `putt/2`, `putb/3`; `standard_output_file` `putt/3`.
- `ref/native` `--size`: one PE with 100 M cells of heap, for INSTALL's four
  with 32 M words each.
- Speed, `app_link` runs only: a window's text is put by the host
  (`app_link.fast_text`, the same dots: `test_app_link.py`
  test_text_same).

Not modelled: "Set package of Debugger"; the translator's class is typed
with its package. `Total_time` prints 0: the PSI's clock stands still in
these runs.
