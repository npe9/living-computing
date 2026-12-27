# ref/psinative: a native engine for the KL0 machine (OURS)

Work in progress; see "The boundary" below for what runs where.

## The boundary (stage 1)

`psi/kl0.py` models the PSI's KL0/ESP machine; SIMPOS, its stand-ins and
the applications run on it.  Around it are some 75 Python files that hold
its terms and its registers in their hands: the SIMPOS models
(`SIMPOS_MODELS`: files, windows, fonts, the library), the screen
(`psi/windev.py`), the FEP side (`psi/fep_bridge.py`, `psi/mendels.py`),
the applications' sessions and the tests.  So the cut is made at the
instruction, inside `kl0.Machine`, and not at a process or a socket:

| Native (Rust, `src/`) | Python (`psi/`, unchanged) |
|---|---|
| the instruction loop, every KL0 instruction, unification, binding, trail | what the engine passes on: a refusal, a trap, an operand pattern it does not cover, each by kl0.py's own `op_` handler |
| registers, environments, continuations, choice points, cut barriers | the SIMPOS models, called with the machine as they always were |
| variables (`kl0.Var`) and the terms the instructions make | the terms' classes (`Cons`, `Vec`, `Str`, `Instance`, ...) |
| the built-ins; ESP sends (method caches), combined methods, slots, `new/2` from constants | class loading, linearisation and method tables (`psi/librarian.py`), espc |
| saving and restoring a process's registers | which process runs next (kl0.py's dispatcher), the idle hook |
| | windows and screen, the FEP and SCSI link |

The engine is a CPython extension module (`psinative.py` loads it).  The
terms are kl0.py's own objects, read and written in place, so a model or a
test sees the same term the instructions do and nothing is copied or
translated between them.  LABEL: this is a departure from `ref/native`,
whose heap is its own array of words: here the heap is Python's.
