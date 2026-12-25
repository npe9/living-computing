"""fortran4 -- host-side executable specification of a 7030 FORTRAN IV
compiler.

>>> A RECONSTRUCTION.  No code, listing or generated object program of IBM's
>>> compiler is held.  The LANGUAGE is C22-6751 (May 1963), cited by printed
>>> page; the PHASES are the five boxes of C22-6729 p.7 Fig. 1; the OBJECT
>>> CONVENTIONS are C22-6751 pp.23-24, 30-32 and App. C.  Everything inside a
>>> phase, the text between phases and every generated instruction is CHOSEN
>>> here.  Only behaviour can be checked.  docs/fortran4_compiler.md <<<

One module per documented phase, each a function from text lines to text
lines (sx.py's notation), so what passes between phases can be read:

    syntax.py   PH3    SYNTAX      cards -> statements in prefix form
    glean.py    PH2-1  DATA GLEAN  names resolved, types, storage map
    expand.py   PH2-2  EXPANSION   statements -> elementary macros
    index.py    PH2-3  INDEXING    subscripts -> index registers, addresses
    smac1.py    PH1    EXPANSION   macros -> STRAP II source
                (ph1.smac, smacgen.py: the same as SMAC I generators)

deck.py splits a job deck and drives the chain; assembly.py assembles with
strap/strap2 (and strap_asm as a second opinion).  The loader is not part of
the compiler: tests/fortran4_job.py, a stand-in for BSS.
"""
from .common import CompileError                                 # noqa: F401
from .deck import Unit, compile_cards, compile_deck, split_deck  # noqa: F401
