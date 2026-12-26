#!/usr/bin/env python3
"""smac7030_build.py -- RECONSTRUCTION scaffolding for the 7030 SMAC
(docs/smac_7030.md): compiles generators to relocatable 7030 images and
builds a loadable deck of the shell, the operation table, the library and
the input cards.

>>> SCAFFOLDING, labelled.  J28-6128 p.3 says generators were compiled by
>>> SMAC itself, with a special library of generators for the Generator
>>> Language statements, and p.2 says a library updating program added them
>>> to the library tape.  This Python file stands in for both until the
>>> 7030 SMAC can do it (docs/smac_7030.md, the order of work). <<<

CHOSEN (docs/smac_7030.md): core above the deck holds the inner-macro stack.
A Generator Language statement compiles to
SIC,$15 / B,Qxxx($2) / half-word arguments.  Not chosen: a generator is
assembled at origin 1000(10) (C22-6728-1 pp.241, 249), and X1 is where it lies
less that, so it can load anywhere (J28-6128 p.3, p.13 item 2).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import charsets                                     # noqa: E402
import smac                                         # noqa: E402
import strap_asm                                    # noqa: E402

SHELL = os.path.join(HERE, "..", "decks", "smac7030_shell.strap")
SPECIAL = os.path.join(HERE, "..", "decks", "smac_special_library.smac")
NFLAG = "(8)777777.0"
Q_SYMBOLS = ("QEXIT", "QBGEN", "QOUTF", "QOUTV", "QMVPT", "QOUT", "QGETL",
             "QKPEQ", "QKPNE", "QKCEQ", "QKCNE", "QDBUGB", "QMIBIT", "QCIBIT",
             "QMACBIT", "QINBIT", "QERRBIT", "QERR", "QCOUNT", "QPT1", "QPT2",
             "QPT3", "QPT4", "QPT5", "QLIT", "QCN", "QGUB",
             "QPARM", "QPUTC", "QFAIL", "QNUMB", "QPTCK", "QINPT")
POINTERS = ("QPT1", "QPT2", "QPT3", "QPT4", "QPT5")
COMPARES = {"MKPEQ": "QKPEQ", "MKPEQI": "QKPEQ", "MKPNEQ": "QKPNE", "MKPNEQI": "QKPNE",
            "MKCEQ": "QKCEQ", "MKCEQI": "QKCEQ", "MKCNEQ": "QKCNE", "MKCNEQI": "QKCNE"}
# An (IQSx) end mark must not occur in its text.  C28-6129 p.16: "any legal card
# code character except ), ' (8-4), ;(11-0), and blank".  41 of them, so that a
# 40-column part always has one free.
MARKS = "?\"&:=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ORIGIN = 1000            # words, decimal: C22-6728-1 pp.241, 249 (docs/smac_7030.md)


# the cells that build() puts after the shell
STUB = "".join(f"{n:<8}DD(BU,64), 0\n" for n in (
    "OPTX", "QINP0", "QOUTP", "FP", "OUTCNT", "LIBSW", "TCTLD", "LSIZE", "LAREA", "BUFF",
    "POOLP")) + "        END, START\n"


class BuildError(Exception):
    pass


def iqs_text(text, width):
    """An (IQSx)DD of WIDTH characters.  A literal covers only its own
    length, so it is padded, or core past it reads back uninitialised."""
    text = text.ljust(width)
    if len(text) != width:
        raise BuildError(f"text wider than {width}: {text!r}")
    for m in MARKS:
        if m not in text:
            return f"(IQS{m})DD(BU,{width * 8},8),{text}{m}"
    raise BuildError(f"no end mark is free for {text!r}")


def iqs_card(text):
    text = text.ljust(80)
    if all(m in text for m in MARKS):       # no mark is free: the words themselves
        return "\n".join(f"        DD(BU,64), (16){w:x}" for w in card_words(text))
    return "        " + iqs_text(text, 80)


def card_words(text):
    """The ten words an 80-column card must be, computed apart from the
    assembler."""
    text = text.ljust(80)
    words = []
    for w in range(10):
        v = 0
        for ch in text[w * 8:w * 8 + 8]:
            v = (v << 8) | charsets.IQS[ch]
        words.append(v)
    return words


def fmt_bits(bits):
    return f"{bits // 64}.{bits % 64}"


def pointer(name):
    if name not in POINTERS:
        raise BuildError(f"{name} is not QPT1-QPT5 (p.5)")
    return name


def number(n, what):
    n = int(n)
    if n < 0:
        raise BuildError(f"{what} is negative")
    return n


def compile_generator(gen, q, library=None):
    """A generator's source -> STRAP text, assembled at origin 1000(10).  Word 0 is
    the generator's usage bit, behind QGUB (p.13).  A STRAP statement in the
    logic is assembled as it stands, which is why p.13 items 2-3 make its
    references go through X1 and X2.  A SMAC statement in the logic (p.12)
    is expanded first.  The SYN cards come last, as MEGEN puts them (p.5)."""
    out = [f"        SLC, {ORIGIN}.0", "        DD(BU,64), 0",
           "        SIC, $15", "        B, QBGEN($2)"]

    def call(tag, q_name, *args):
        out.append(f"{tag:<8}SIC, $15")
        out.append(f"        B, {q_name}($2)")
        out.extend(f"        , {a}" for a in args)

    def logic_statement(tag, var, depth=0):
        f = smac.split_args(var)
        op, a = f[0], f[1:]
        if op == "MEXIT":
            out.append(f"{tag:<8}B, QEXIT($2)")
        elif op == "MOUTF":
            if len(a) % 2 or len(a) > 30:
                raise BuildError("MOUTF: up to 15 (SK, n) pairs (p.7)")
            args = [len(a) // 2]
            for name, n in zip(a[0::2], a[1::2]):
                args += [name, int(n)]
            call(tag, "QOUTF", *args)
        elif op == "MOUTV":
            if len(a) % 3:
                raise BuildError("MOUTV takes sets of three (p.10)")
            if sum(1 for m in a[0::3] if m == "N") > 1:
                raise BuildError("MOUTV: only one M may be N (p.10)")
            args = [len(a) // 3]
            for m, name, k in zip(a[0::3], a[1::3], a[2::3]):
                args += [NFLAG if m == "N" else int(m), name, int(k)]
            call(tag, "QOUTV", *args)
        elif op == "MMVPT":
            src, n, dst = a
            call(tag, "QMVPT", pointer(src),
                 NFLAG if n == "QCN" else number(n, "MMVPT's N (p.5: positive)"), pointer(dst))
        elif op == "MOUT":
            call(tag, "QOUT", pointer(a[0]), len(a) - 1, *a[1:])
        elif op == "MGETL":
            call(tag, "QGETL", pointer(a[0]), number(a[1], "MGETL's N"))
        elif op in COMPARES:
            ptr, n, chars, target = a
            if not 1 <= len(chars) <= 8 or "," in chars or " " in chars:
                raise BuildError(f"{op}: one to eight characters, no comma or blank (p.6)")
            words = card_words(chars.ljust(8))[0]
            call(tag, COMPARES[op], pointer(ptr), number(n, f"{op}'s N"), len(chars), target)
            out.append(f"        DD(BU,32), (16){words >> 32:x}")
            out.append(f"        DD(BU,32), (16){words & 0xffffffff:x}")
        elif library is not None and op in library:
            if depth > 20:
                raise BuildError("macros nested too deeply in generator logic")
            expanded = smac.Processor(library)
            for img in expanded.run([(" " + tag.ljust(8) + var).rstrip()]):
                c = smac.Card.parse(img)
                logic_statement(c.tag, smac.split_comment(c.var)[0].strip(), depth + 1)
        elif op in smac.GL_OPS:
            raise BuildError(f"{gen.ops}: {op} may not appear in a generator's logic here")
        else:
            out.append(f"{tag:<8}{var}")

    for b in gen.logic:
        tags = [t for t, pc in gen.labels.items() if gen.logic[pc] is b]
        logic_statement(tags[0] if tags else "", b["var"])
    for name, statements in gen.skeletons.items():
        cards = [c for group in statements for c in group]
        out += ["        CNOP", f"{name:<8}DD(BU,24), {len(cards)}", "        CNOP"]
        out += [iqs_card(c.src[:80].rstrip()) for c in cards]
    out += [f"{k:<8}SYN, {fmt_bits(q[k])}" for k in Q_SYMBOLS]
    out.append(f"        END, {ORIGIN + 1}.0")
    return "\n".join(out) + "\n"


def link_generator(text):
    p = strap_asm.assemble(text)
    words = dict(p.words)
    if not words:
        raise BuildError("an empty generator")
    if min(words) != ORIGIN:
        raise BuildError(f"a generator starts at {min(words)}, not {ORIGIN}")
    return [words.get(i, 0) for i in range(ORIGIN, max(words) + 1)]


def shell_symbols():
    """The branch table's symbols, from the shell as it stands."""
    stub = STUB
    sym = strap_asm.assemble(open(SHELL).read() + stub).symtab
    return {k: sym[k] for k in Q_SYMBOLS}


def special_library():
    """decks/smac_special_library.smac -> (Library, [(names, source cards)]).
    p.3's special library tape, as source.  The stand-in above compiles it the
    first time, and after that SMAC can compile it (tests/check_smac7030.py)."""
    q = shell_symbols()
    syns = [" " + f"{k:<8}SYN, {fmt_bits(q[k])}" for k in Q_SYMBOLS]
    lib, groups, names, cards = smac.Library(), [], None, []

    def close():
        if names:
            lib.add(names, "\n".join(cards))
            groups.append((names, cards))

    for line in open(SPECIAL).read().splitlines():
        if line.startswith("!!OP"):
            close()
            names, cards = line.split()[1:], []
        elif line.startswith("!!SYNS"):
            cards += syns
        elif not line.startswith("!"):
            cards.append((" " + line[:9].strip().ljust(8) + line[9:]).rstrip())
    close()
    return lib, groups


def split_compiled(cards):
    """SMAC's output cards -> one STRAP text per generator, ending at each END.
    A statement that opens with (IQS..) is text, apostrophes and all, so it is
    not sent through smac.to_scaffold's comment split."""
    texts, cur = [], []
    for img in cards:
        c = smac.Card.parse(img)
        if c.var.startswith("(IQS"):
            cur.append(c.tag.ljust(8) + c.var.rstrip())
            continue
        cur.append(smac.to_scaffold([img]).rstrip("\n"))
        if smac.split_args(smac.split_comment(c.var)[0].strip())[0] == "END":
            texts.append("\n".join(cur) + "\n")
            cur = []
    if cur:
        raise BuildError(f"cards after the last END: {cur[:3]}")
    return texts


def library_cells(areas):
    """The cells of the shell's library half.  areas is None, or the table of
    contents and the library as type areas hold them (strap/genlib.py), from
    which the shell then takes its generators; it has no table of its own."""
    if areas is None:
        return [f"{n:<8}DD(BU,64), 0" for n in
                ("LIBSW", "TCTLD", "LSIZE", "LAREA", "BUFF", "POOLP")]
    table, lib = areas
    # An in-core copy ends where the type area does, and FETCH reads a whole
    # block, so the copy is filled out with zeros to one.
    fill = -len(lib) % 2045
    return ["LIBSW   DD(BU,1), 1", "        CNOP",
            f"LSIZE   DD(BU,24), {len(lib)}", "        CNOP", "TCTLD   SYN, $",
            *[f"        DD(BU,64), (16){w:x}" for w in table],
            "LAREA   SYN, $", *[f"        DD(BU,64), (16){w:x}" for w in lib],
            f"        DRZ(BU,64), {fill}" if fill else "        CNOP",
            "BUFF    DRZ(BU,64), 2045",
            "POOLP   XW, POOL, 0, 0", f"POOL    DRZ(BU,64), {len(lib)}"]


def build(library, ops, cards, out_cards, uniq_start=None, areas=None):
    """The whole deck.  Returns (deck text, dict of the build's facts).
    uniq_start sets the /Q/ counter's four digits, so a test can reach its
    carries and its limit without ten thousand executions.  With areas (see
    library_cells) library and ops are not used."""
    shell = open(SHELL).read()
    if uniq_start:
        if shell.count("Q0000?") != 1:
            raise BuildError("the shell's /Q/ counter has moved")
        shell = shell.replace("Q0000?", f"Q{uniq_start}?")
    stub = STUB
    sym = strap_asm.assemble(shell + stub).symtab
    q = {k: sym[k] for k in Q_SYMBOLS}

    images, seen = [], {}
    if areas is not None:
        ops = []
    for op in ops:
        g = library.gens[op]
        if id(g) not in seen:
            seen[id(g)] = len(images)
            images.append(link_generator(compile_generator(g, q, library)))
    tail = ["        CNOP", "OPTAB   SYN, $"]
    offs, n = [], 0
    for im in images:
        offs.append(n)
        n += len(im)
    for op in ops:
        smac.check_op(op)
        name = op.ljust(9)
        tail += ["        " + iqs_text(name[:8], 8),
                 f"        , LIB+{offs[seen[id(library.gens[op])]]}.0",
                 "        " + iqs_text(name[8], 4)]
    tail += ["        CNOP", f"OPTX    XW, OPTAB, {len(ops)}, 0",
             f"QINP0   XW, INBUF, {len(cards)}, 0",
             "QOUTP   XW, OUTBUF, 0, 0", "FP      XW, STACK, 0, 0",
             *library_cells(areas), "        CNOP", "LIB     SYN, $"]
    image = [w for im in images for w in im]
    for w in image:
        tail.append(f"        DD(BU,64), (16){w:x}")
    tail += ["        CNOP", "INBUF   SYN, $"]
    for c in cards:
        tail.append(iqs_card(c))
    tail += ["        CNOP", "OUTCNT  DD(BU,64), 0",
             f"OUTBUF  DRZ(BU,64), {out_cards * 10}",
             "STACK   SYN, $",
             "        END, START"]
    deck = shell + "\n".join(tail) + "\n"
    p = strap_asm.assemble(deck)
    # controls that need no simulator: the assembler stored what was meant
    for i, c in enumerate(cards):
        for j, w in enumerate(card_words(c)):
            got = p.words.get(p.symtab["INBUF"] // 64 + i * 10 + j)
            if got != w:
                raise BuildError(f"input card {i} word {j}: {got} != {w}")
    for i, w in enumerate(image):
        if p.words.get(p.symtab["LIB"] // 64 + i) != w:
            raise BuildError(f"library word {i} did not land")
    return deck, {"prog": p, "symtab": p.symtab,
                  "outcnt_word": p.symtab["OUTCNT"] // 64,
                  "lib_words": len(image), "words": len(p.words)}
