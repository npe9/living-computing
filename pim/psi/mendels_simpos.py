#!/usr/bin/env python3
"""SIMPOS methods MENDELS's ESP half needs (psi/mendels.py, 2026-11-27),
as kl0 models (Python): stand-ins, NOT SIMPOS, whose classes are lost.
Each has its grade below or in its docstring.

1. simpos##standard_io_buffer's text methods.  The class's slots and
creator are the stand-in psi/standin/standard_io_buffer.esp.

PRINTED, the 1990 ESP manual (IFS manuals/esp ESPtex program-e.tex
6733-6745, program-j.tex 6470-6480, Example 3 "Conversion between string
(heap) and global stack"):

    ?- :create(#standard_io_buffer,B).
    ?- :putl(B,"p(1,2)."),:putl(B,"[1,2].").
    ?- :gett(B,CP).          CP= p(1,2)
    ?- :gett(B,List).        List= [1,2]
    ?- :putt(B,[1,2]), :putt(B,p(1,2)).
    ?- :getl(B,S)            S= "[1,2]p(1,2)"

(the manual's `put1`/`get1` are putl/getl in the TeX's font, as every
held caller spells them).  So what putl and putt write is what gett and
getl read: one buffer, written at its end and read from its front.
putl/2 writes a newline BEFORE its line, none on an empty buffer (MENDELS's
recommended gaps, owner decision 2026-11-30: the layout of
standard_output_file putl/2, KNOWN-PLAINTEXT from the held
mendels/example1-3.mdl; for the buffer INFERENCE), so `p(1,2).` then
`[1,2].` are two lines and read as two terms (the end `.` of the last one
at the end of the text), and gett/2 takes the one layout character after
a term's `.` with it (as a Prolog read does), so the getl/2 after the two
putt/2s reads "[1,2]p(1,2)".  Before 2026-11-30 the newline came after
the line (INFERENCE from the example, which both layouts satisfy).

INFERENCE from the held caller, MENDELS esp_device.esp:146-170 (to_string/
3, to_term/3) and esp_util.esp:28-33: `:reset(B)` empties the buffer
before a conversion and `:reread(B)` is sent between the writes and the
reads; here reset empties the text and its read position, reread puts
the read position back to the front (OURS: in the printed example the
reads follow the writes with no reread, so a write is readable at once
here too).

INFERENCE from the same caller: a term is read from text with no ending
`.`: MENDELS converts "start", "load_library", ... (main.kl1 call_loop/3,
esp_device.esp esp_control/2), strings with no period, by putl then
gett, on both sides; here the end of the text ends the last term.

INFERENCE from the held callers (the owner's decision, 2026-11-30: "Go"):
gett/2 on text the reader cannot read FAILS, it does not refuse.  MENDELS
bind_win.esp buffer/2 (:345-354) reads a name typed by putl then gett,
and its second clause, reached when gett/2 fails, gives MENDELS's own
message (`:error(#system_io,bind,2,[String]), !, fail`); extern.esp
testname/2 (:408-414) tests a name by reading it (string_to_term/2) and
falls through to mk_dat/2's last clause, `:error(#system_io, extern, 1,
[String])`.  The buffer's operator pool (the owner's decision, 2026-12-01, in-session:
"Yes to both"): gett/2 reads with the pool get_parsing_operator/2 gave
(standin/standard_io_buffer.esp), as standard_input_file gett/2 reads
with its own (psi/esp_reader.py module doc, OpReader): HELD-SOURCE,
MENDELS extern.esp:99-102 initialize/1 adds `!` and `?` (xf 200) and `$`
(xfx 200) to the pool of #e_i_w_controler!buf, the buffer extern.esp
string_to_term/2 (:1235-1240) and listChk/2 (:716-720) read with; so a
port name `in!` reads as the term `!(in)` there, not an atom, and
mk_dat/2 (:393-405) takes its second clause (the name `in`, an inport)
without gett/2 failing.  A buffer whose pool was never asked for reads
as before.  Before 2026-12-01 the pool was kept and not read (an owner
decision pending, psi/readme/mendels_drives.md "MENDELS's operator
pool").

Only this buffer's gett/2 fails: the login files' reader
(standard_input_file gett/2, kl0.py input_gett) and psi/esp_reader.py
itself are unchanged, and still refuse loudly.

The writer (putt) is simpos_files.unparse (2026-11-30, owner decision:
one writer with standard_output_file's): its layout KNOWN-PLAINTEXT
against the held mendels/example1-3.med (no spaces, the comma term bare
at the top, a symbol atom bare), the rest OURS as labelled there; it
writes the printed p(1,2) as `p(1,2)` (a compound term is a vector in
KL0, psi/esp_reader.py's convention).  The reader is psi/esp_reader.py's
(OURS).
"""
import re

import esp_reader


def write(K, t, ops=None, quote=True):
    """putt/2's text: simpos_files.unparse, standard_output_file's writer
    (MENDELS's next gaps, owner decision 2026-11-30, "Go": one writer for
    both classes).  Its layout is KNOWN-PLAINTEXT (the held
    mendels/example1-3.med, which save_file/7 wrote with :putt; see
    unparse): no spaces, the comma term bare at the top and bracketed as
    an argument, a symbol-character atom bare.  Before 2026-11-30 this
    buffer had its own OURS writer (`'.'` quoted, `$` names quoted, the
    comma term written as ','(A,B))."""
    import simpos_files
    if ops is not None:
        return simpos_files.unparse(K, t, who='standard_io_buffer', ops=ops, quote=quote)
    return simpos_files.unparse(K, t, who='standard_io_buffer', quote=quote)


def read_default(K, text, pool):
    """read_one, and for a buffer whose pool was never asked for (POOL
    None), text that does not read so is read with the pool's default, the
    system operators (esp_reader SYSTEM_OPS).  HELD-SOURCE: MENDELS's run
    (test_mendels_drive CONSTRAIN, 2026-12-27) reads
    `[ormethod(or1/or,['$t2_1','$t2_2'],t2)]`, its own names (expand_mdl
    .esp:80 `(Name/or)), with a buffer it gave no operator; before,
    gett/2 failed there and the or-method never lit.  INFERENCE that a
    new buffer's pool is not empty, as esp_reader's module doc says of a
    file's.  Only text that failed before reads otherwise."""
    try:
        return read_one(K, text, pool)
    except ValueError as e:
        if pool is not None:
            raise
        try:
            return read_one(K, text, [])
        except ValueError:
            raise e from None


def read_one(K, text, pool=None, names=None):
    """read_term, and once more with the system operators for a text that the
    plain read refuses (celplace, IFS No.57, 2026-12-27: vpnr_parser.esp
    get_positions/3 reads a pin's place, `(10-40,570)`, with gett/2 and takes
    it as `(`(X1-X2),Y)`; so a buffer given no operator pool has SIMPOS's own
    operators.  INFERENCE; what read before reads as before)"""
    if pool is not None:
        return read_term(K, text, pool, names)
    seen = None if names is None else dict(names)
    try:
        return read_term(K, text, None, names)
    except ValueError as plain:
        if names is not None:
            names.clear()
            names.update(seen)
        try:
            return read_term(K, text, [], names)
        except ValueError:
            raise plain


def read_term(K, text, pool=None, names=None):
    """(term, rest) of TEXT: the first term, ended by `.` or by the
    text's end (module doc).  None when TEXT holds no term.  POOL: None,
    or the buffer's operator pool [(Op, Type, Priority), ...] newest
    first (kl0 Machine.input_pool), read as psi/esp_reader.py reads a
    standard_input_file with one (module doc, "the operator pool").
    A class definition `class NAME has ... end.` at the start is ONE term,
    {class, {has, Name, Text}}, as a standard_input_file reads it
    (esp_reader.class_segments; CHAL, IFS No.15, 2026-12-08: control.esp
    consult/1 catalogues the buffer its translator wrote a class into,
    and the held COPY of library_utility reads it with gett/2, cil
    ds_bep.esp catalogue_by_tap; before, the text did not read)"""
    lead = re.match(r'(?:\s|%[^\n]*)*', text).end()
    if esp_reader.CLASS_HEAD.match(text, lead):
        mt = esp_reader.CLASS_HEAD.match(text, lead)
        end = esp_reader.class_end(text, mt.end())
        return esp_reader.class_term(K, mt.group(1), text[lead:end]), text[end:]
    ops = None if pool is None else esp_reader.op_table(pool)
    ends = []
    toks = esp_reader.tokens(text) if ops is None else esp_reader.tokens_ops(text, ends, ops)
    if not toks:
        return None
    if toks[0][0] == 'end':
        # KNOV (IFS No.21, 2026-12-09): a full stop with no term before it
        # reads as the atom '.'.  fman.esp:46-63 starts the buffer it
        # copies a rule file into with `:putb(Buff,". ",2)` and reads that
        # first with `:gett(Fobj,Path)`, then `make_path(Path,"esp",P1)`
        # sends get_atom_string/3 to it: so SIMPOS's gett/2 read something
        # there, an atom (INFERENCE from that use; which atom is UNKNOWN,
        # '.' OURS); trans_rnode/3 (:172-180) reads it with gett/2 too and
        # make_rnode/3's catch-all clause skips it.  Before, a syntax
        # error: gett/2 failed and every rule after the first frame's was
        # dropped without a word.
        mt = re.compile(r'(?:\s|%[^\n]*)*\.').match(text)
        rest = text[mt.end():]
        if rest[:1].isspace():
            rest = rest[1:]
        return K.Atom('.'), rest
    j = 0
    while j < len(toks) and toks[j][0] != 'end':
        j += 1
    r = esp_reader.Reader(K, toks[:j]) if ops is None else esp_reader.OpReader(K, toks[:j], ops)
    if names is not None:
        # gett/4's table (OURS: the reader's own name -> variable map,
        # seeded with VarsIn's and read back after the term)
        r.vars = names
    t = r.term(1200)
    if r.i != len(r.t):
        raise ValueError('reader: trailing %r' % (r.t[r.i:],))
    # the rest of the text after the term's end: found again by its tokens
    # (OURS: the text after the `.`, or nothing)
    if j == len(toks):
        return t, ''
    if ops is not None:
        # the `.` token's end (esp_reader.tokens_ops ENDS: a `-N` it split
        # is two tokens there, one in the text)
        pos = ends[j]
    else:
        n = 0
        pos = 0
        while n <= j:
            mt = esp_reader.TOKEN.match(text, pos)
            pos = mt.end()
            if mt.lastgroup != 'ws':
                n += 1
    # the layout character after the `.` goes with it (module doc)
    if text[pos:pos + 1].isspace():
        pos += 1
    return t, text[pos:]


# The label of each model's behaviour (agent_rules.md; test_mendels
# test_models_labelled checks every model installed has one):
# RECONSTRUCTED-FROM-MANUAL: the ESP manual's Example 3 (module doc)
LABELS = {
    ('simpos##standard_io_buffer', 'instance', 'putl', 2): 'RECONSTRUCTED-FROM-MANUAL (the newline before the line: INFERENCE from the held .mdl layout)',
    ('simpos##standard_io_buffer', 'instance', 'putt', 2): 'RECONSTRUCTED-FROM-MANUAL (the writer simpos_files.unparse: layout KNOWN-PLAINTEXT, held example*.med; a variable occurring twice named as putt/4 names, INFERENCE from CHAL translate.esp:198-201, 2026-12-08; rest OURS)',
    ('simpos##standard_io_buffer', 'instance', 'putt', 3): 'INFERENCE (putt/4 without VarsOut: the table\'s variables written as their names; HELD-SOURCE callers MENDELS interf.esp:377-381 atom_string/4 and CHAL translate.esp:248-252; a variable the table does not name gets putt/4\'s name: INFERENCE, CHAL 2026-12-08)',
    ('simpos##standard_io_buffer', 'instance', 'putt', 4): 'INFERENCE (as standard_output_file putt/4, simpos_files.output_putt4\'s labels; HELD-SOURCE caller KNOV cg.esp:377-397, 2026-12-09; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'size', 2): 'INFERENCE (selector USAGE KNOV fman.esp:172-178; the count of characters from the name; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'gett', 2): 'RECONSTRUCTED-FROM-MANUAL (the end-of-text term INFERENCE; failing on unreadable text INFERENCE; the operator pool read HELD-SOURCE extern.esp:99-102, owner-confirmed 2026-12-01; the reader OURS)',
    ('simpos##standard_io_buffer', 'instance', 'getl', 2): 'RECONSTRUCTED-FROM-MANUAL',
    ('simpos##standard_io_buffer', 'instance', 'gett', 4): 'INFERENCE (INTERPOLATED: selector and arguments USAGE docs/simpos/subsystems/window.md gett/4 rows, "read a term with a variable-name table"; the table\'s entries {Name, Var} as standin/symbolizer.esp get_variable/5\'s, VarsOut the new names at VarsIn\'s head: INFERENCE; HELD-SOURCE caller MENDELS med_buff.esp:153-155; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'putb', 3): 'INFERENCE (INTERPOLATED: selector and meaning USAGE docs/simpos/subsystems/window.md putb/3 rows, "write the first Len characters, no newline"; HELD-SOURCE caller MENDELS med_buff.esp:147-149 putb_S/2; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'reset', 1): 'INFERENCE',
    ('simpos##standard_io_buffer', 'instance', 'reread', 1): 'INFERENCE',
    ('simpos##symbolizer', 'class', 'is_object', 2): 'INFERENCE',
    ('simpos##character', 'class', 'is_special', 2): 'INFERENCE (the range INTERPOLATED from kappa2 RDO.MAC:373-374; failing on a non-integer)',
    ('simpos##library_utility', 'instance', 'get_packages_with_wildcard', 3): 'INFERENCE',
    ('simpos##library_utility', 'instance', 'get_classes', 4): 'INFERENCE',
    ('simpos##library_utility', 'instance', 'get_classes_with_wildcard', 5): 'INFERENCE',
    ('simpos##library_utility', 'class', 'loading_lines', 3): 'OURS (the line HELD-SOURCE)',
    ('simpos##process', 'instance', 'refute_in', 5): 'INFERENCE (the catchers not installed: OURS)',
    ('simpos##wildcard', 'class', 'string', 4): 'INFERENCE (from MENDELS; the matcher OURS)',
}


def unparsing_ops(K, m, b):
    """PAPYRUS (IFS No.23, 2026-12-10): the operators of the unparsing
    pool the buffer was given (standin/standard_io_buffer.esp
    set_unparsing_operator/2, slot `unparsing_operators`) over the
    writer's own, or None when none was given (every caller before
    PAPYRUS: their text is unchanged).  INFERENCE: a buffer writes with
    the pool it is given to write with; the held papyrus##
    temporary_buffer (a standard_io_buffer) sizes a term with putt/2
    after the pretty printer gives it the window's unparsing pool
    (demo/EDITOR/temporary.esp.1:12-15, pmacs_pretty.esp.1:20-23).
    OURS: the newest entry of a name and kind wins, as
    apps_simpos.window_written overlays a window's pool.
    The MENDELS formula step (2026-12-27): with no unparsing pool given,
    the parsing pool, if one was asked for, as get_unparsing_operator/2
    already answers.  SCREENSHOT, FGCS'92 demo 18 (92jDEMO18.pdf p4): the
    TSL pane shows its formulas with the operators, and its text is this
    buffer's putt/2 (HELD-SOURCE tsl_input.esp:672-684 ck_syntax/4), whose
    only pool work is get_parsing_operator/2 and add_operator/4 (:62-104).
    Before, quoted functors, `'::'(a,b)`."""
    import esp_reader
    import simpos_files
    try:
        u = K.deref(m.get_slot(b, 'unparsing_operators'))
        if not isinstance(u, K.Instance):       # (a file has no such pool: None)
            u = K.deref(m.get_slot(b, 'operators'))
    except Exception:
        return None
    if not isinstance(u, K.Instance):
        return None
    ops = {k: dict(v) for k, v in simpos_files.write_ops().items()}
    t = K.deref(m.get_slot(u, 'operators'))
    entries = []
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        t = K.deref(t.args[1])
        entries.append([K.deref(x) for x in (e.args[0], K.deref(e.args[1]).args[0],
                                             K.deref(K.deref(e.args[1]).args[1]).args[0])])
    for op, typ, pr in reversed(entries):
        if op.name in (',', '|'):
            continue
        ops.setdefault(op.name, {})[esp_reader.kind_of(typ.name)] = (pr, typ.name)
    return ops


def install(models, K):
    """Add the buffer's text methods to kl0's SIMPOS_MODELS."""
    C = 'simpos##standard_io_buffer'

    def text(m, b):
        t = K.deref(m.get_slot(b, 'text'))
        return t.text.replace('<000a>', '\n') if isinstance(t, K.Str) else ''   # a file's line end (celplace)

    def set_text(m, b, s, pos=None):
        v = K.Str('')
        v.text = s
        m.set_slot(b, 'text', v)
        if pos is not None:
            m.set_slot(b, 'position', pos)

    def recv(m, n):
        b = K.deref(m.x[n])
        if not isinstance(b, K.Instance):
            raise K.Refusal('simpos', 'standard_io_buffer: receiver %r' % (b,))
        return b

    def string_arg(m, i, what):
        s = K.deref(m.x[i])
        if not isinstance(s, K.Str):
            raise K.Refusal('unbound argument' if isinstance(s, K.Var) else 'simpos',
                            'standard_io_buffer %s of %r' % (what, s))
        return s.text

    def reset(m):
        set_text(m, recv(m, 0), '', 0)
        m.proceed()

    def reread(m):
        m.set_slot(recv(m, 0), 'position', 0)
        m.proceed()

    def putl(m):
        # the newline BEFORE the line, none on an empty buffer (MENDELS's
        # recommended gaps, owner decision 2026-11-30): the layout of
        # standard_output_file putl/2 (simpos_files.output_line,
        # KNOWN-PLAINTEXT, the held mendels/example1-3.mdl); for the buffer
        # INFERENCE.  Every held MENDELS caller resets the buffer before
        # one putl/2 (bind_win.esp:347, esp_device.esp:158,165,
        # extern.esp:717,1236,1438, comp_kl1.esp:38, flat_mdl.esp:1491,
        # fmparts.esp:166, esp_util.esp:36), so the empty-buffer rule is
        # what they meet
        b = recv(m, 1)
        old = text(m, b)
        set_text(m, b, old + ('\n' if old else '') + string_arg(m, 0, 'putl/2'))
        m.proceed()

    def putt(m):
        b = recv(m, 1)
        set_text(m, b, text(m, b) + write(K, m.x[0], unparsing_ops(m, b), quoting(m, b)))
        m.proceed()

    def quoting(m, b):
        """False after :unquote_atom(Buf) (standin/standard_io_buffer.esp,
        cbcdss 2026-12-27), as standard_output_file's (DISC)"""
        try:
            q = K.deref(m.get_slot(b, 'quote_atom'))
        except Exception:
            return True
        return not (isinstance(q, K.Atom) and q.name == 'off')

    def unparsing_ops(m, b):
        return globals()['unparsing_ops'](K, m, b)

    def putt3(m):
        """:putt(Buf, Term, Table).  HELD-SOURCE caller: MENDELS
        interf.esp:377-381 atom_string/4 (the execute phase's
        interface_data, TEMP>interface.kl1: an object or method name
        written, then read back by getl/2), with Table [] or the one
        gett/4 gave (:236-241 pool/3).  Not in the SIMPOS tables we hold
        (docs/simpos/subsystems/window.md lists putt/2 and putt/4 only).
        INFERENCE: putt/4 (simpos_files.output_putt4) without VarsOut,
        the table's {Name, Var} variables written as their names.  A
        variable the table does not name gets putt/4's name (`A`, `B`,
        ..., skipping the table's: simpos_files.putt_names), INFERENCE:
        CHAL (IFS No.15, 2026-12-08) writes each clause it translates
        with `:putt(Out, Clause, CVI)` (translate.esp:248-252), CVI the
        table gett/3 read with the clause, and the translation adds
        variables of its own (the In, Out, W threaded through every
        goal), which the class read back must keep apart.  Before
        2026-12-08 such a variable refused (OURS; no held output shows
        putt/3's choice)."""
        import simpos_files
        b = recv(m, 2)
        names, t = [], K.deref(m.x[1])
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not (isinstance(e, K.Vec) and len(e.args) == 2 and isinstance(K.deref(e.args[0]), K.Str)):
                raise K.Refusal('simpos', 'standard_io_buffer putt/3: table entry %r' % (e,))
            v = K.deref(e.args[1])
            if isinstance(v, K.Var):
                names.append((v, K.deref(e.args[0]).text))
            t = K.deref(t.args[1])
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'standard_io_buffer putt/3: table %r' % (t,))
        names = names + simpos_files.putt_names(K, m.x[0], names)
        set_text(m, b, text(m, b) + simpos_files.unparse(K, m.x[0], who='standard_io_buffer', names=names))
        m.proceed()

    def putt4(m):
        """:putt(Buf, Term, VarsIn, ^VarsOut).  KNOV (IFS No.21,
        2026-12-09): cg.esp:377-397 writes each rule it translates into a
        class source a piece at a time, `:putt(W,I,[],Nvi), :putb(W,",",1),
        :putt(W,O,Nvi,Nv1)`, the table each putt/4 gives passed to the next
        so a variable keeps its name across the pieces.  As
        standard_output_file putt/4 (simpos_files.output_putt4, which
        labels it): the table's variables written as their names, the
        others named (`A`, ... skipping the table's) and added at VarsOut's
        head.  INFERENCE that the buffer's putt/4 is the file's."""
        import simpos_files
        b = recv(m, 3)
        names, t = [], K.deref(m.x[1])
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not (isinstance(e, K.Vec) and len(e.args) == 2 and isinstance(K.deref(e.args[0]), K.Str)):
                raise K.Refusal('simpos', 'standard_io_buffer putt/4: table entry %r' % (e,))
            v = K.deref(e.args[1])
            if isinstance(v, K.Var):
                names.append((v, K.deref(e.args[0]).text))
            t = K.deref(t.args[1])
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'standard_io_buffer putt/4: table %r' % (t,))
        given = simpos_files.putt_names(K, m.x[0], names)
        set_text(m, b, text(m, b) + simpos_files.unparse(K, m.x[0], who='standard_io_buffer',
                                                          names=names + given))
        out = m.x[1]
        for var, name in reversed(given):
            out = K.Cons(K.Vec([K.Str(name), var]), out)
        return m.proceed() if m.unify(m.x[2], out) else m.fail()

    def size2(m):
        """:size(Buf, ^N).  KNOV (2026-12-09): fman.esp:172-178
        trans_rnode/3 `:size(In,0),!` ends its gett/2 loop on an empty
        buffer (census row standard_io_buffer size/2, 4 uses).  N the
        number of characters in the buffer (INFERENCE from the name;
        whether SIMPOS counted the characters not yet read is UNKNOWN:
        the loop ends either way, a gett/2 past the end failing)."""
        b = recv(m, 1)
        return m.proceed() if m.unify(m.x[0], len(text(m, b))) else m.fail()

    def putb3(m):
        """:putb(Buf, String, Len): the first Len characters of String
        appended, no newline (docs/simpos/subsystems/window.md, the putb/3
        rows, USAGE).  HELD-SOURCE caller: MENDELS med_buff.esp:147-149
        putb_S/2, which writes a method's head term piece by piece
        (put_head_meth/2, :86-99) and reads it back with gett/4: reached
        when a link is made (graphic editor link, manual.j:381-383; the
        port step, 2026-12-04).  Body OURS."""
        b = recv(m, 2)
        s = string_arg(m, 0, 'putb/3')
        n = K.deref(m.x[1])
        if not isinstance(n, int):
            raise K.Refusal('unbound argument' if isinstance(n, K.Var) else 'simpos',
                            'standard_io_buffer putb/3 length %r' % (n,))
        set_text(m, b, text(m, b) + s[:n])
        m.proceed()

    def unread(m, b):
        return text(m, b)[K.deref(m.get_slot(b, 'position')):]

    def gett(m):
        b = recv(m, 1)
        rest = unread(m, b)
        try:
            # the buffer's operator pool, when one was asked for (owner
            # decision 2026-12-01, "Yes to both"; module doc)
            got = read_default(sys_K(), rest, m.input_pool(b))
        except ValueError as e:
            # text the reader cannot read: gett/2 fails (the owner's
            # decision, 2026-11-30; INFERENCE from the held callers, module
            # doc), the read position left where it was; the text and why
            # kept on the machine (m.unread, OURS) so that a drive which
            # ends here still names it (psi/mendels_drive.py outcome)
            if not hasattr(m, 'unread'):
                m.unread = []
            m.unread.append((rest, str(e)))
            return m.fail()
        if got is None:
            return m.fail()
        t, after = got
        m.set_slot(b, 'position', len(text(m, b)) - len(after))
        return m.proceed() if m.unify(m.x[0], t) else m.fail()

    def gett4(m):
        """:gett(Buf, Term, VarsIn, VarsOut): gett/2 with a variable-name
        table (docs/simpos/subsystems/window.md gett/4 rows, USAGE).  A
        variable named in VarsIn ({Name, Var} entries, as standin/
        symbolizer.esp get_variable/5 makes them) is that variable; each
        other name gets a new entry before VarsIn, the first read at the
        head (INFERENCE; as term_of_line/5 in kl1graph_simpos.py); an
        unbound VarsIn is read as [] (INFERENCE: med_buff.esp:56-72 pass
        `_CVI`).  `_` is no entry.  Failing
        as gett/2 does.  HELD-SOURCE caller: MENDELS med_buff.esp:153-155
        gett/4 (the method head written by putb/3, read back with its
        variables: the graphic editor's link, manual.j:381-383; the port
        step, 2026-12-04).  Body OURS."""
        b = recv(m, 3)
        table, t = [], K.deref(m.x[1])
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not (isinstance(e, K.Vec) and len(e.args) == 2 and isinstance(K.deref(e.args[0]), K.Str)):
                raise K.Refusal('simpos', 'standard_io_buffer gett/4: table entry %r' % (e,))
            table.append((K.deref(e.args[0]).text, e.args[1]))
            t = K.deref(t.args[1])
        if isinstance(t, K.Var) and not table:
            # an unbound VarsIn (med_buff.esp:56, 62, 68: `_CVI`) read as
            # the empty table (INFERENCE); VarsOut then ends in []
            pass
        elif not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'standard_io_buffer gett/4: table %r' % (t,))
        names = {}
        for n, v in reversed(table):
            names[n] = v
        known = set(names)
        rest = unread(m, b)
        try:
            got = read_one(sys_K(), rest, m.input_pool(b), names=names)
        except ValueError as e:
            if not hasattr(m, 'unread'):
                m.unread = []
            m.unread.append((rest, str(e)))
            return m.fail()
        if got is None:
            return m.fail()
        t, after = got
        m.set_slot(b, 'position', len(text(m, b)) - len(after))
        # VarsOut: the new names, the first read at the head, before
        # VarsIn (or before [] for an unbound VarsIn), as pmacs_window's
        # term_of_line/5 (kl1graph_simpos.py) puts them
        out = K.NIL if isinstance(K.deref(m.x[1]), K.Var) else m.x[1]
        for n, v in reversed(list(names.items())):
            if n not in known:
                nm = K.Str('')
                nm.text = n
                out = K.Cons(K.Vec([nm, v]), out)
        if not m.unify(m.x[0], t):
            return m.fail()
        return m.proceed() if m.unify(m.x[2], out) else m.fail()

    def getl(m):
        b = recv(m, 1)
        rest = unread(m, b)
        if not rest:
            # nothing unread: it fails.  HELD-SOURCE papyrus prover_menu.esp
            # and manipulator.esp getl_all/2, which read a standard_io_buffer
            # line by line until getl/2 fails (2026-12-27; before, "" for ever)
            return m.fail()
        line, _nl, after = rest.partition('\n')
        m.set_slot(b, 'position', len(text(m, b)) - len(after))
        v = K.Str('')
        v.text = line
        return m.proceed() if m.unify(m.x[0], v) else m.fail()

    def sys_K():
        return K

    def is_object(m):
        """:is_object(#symbolizer, X): X is an object (an instance or a
        class).  INFERENCE from MENDELS's use: esp_device.esp to_string/3
        and to_term/3 test a slot that holds 0 until a buffer is made,
        loader.esp load_MENDEL/2 a window slot; the name and the receiver
        are the held send's.  OURS that it never raises"""
        v = K.deref(m.x[0])
        return m.proceed() if isinstance(v, (K.Instance, K.ClassRef)) else m.fail()

    models[('simpos##symbolizer', 'class', 'is_object', 2)] = is_object

    def is_special(m):
        """:is_special(#character, C): C is a JIS special character (a
        symbol), not a letter or a digit.  The selector, the receiver and
        the argument a character code are HELD-SOURCE: kappa2 user_if/pb/
        typewin.esp:382 (and utility/fmp/KMACS.ESP:404) print_image/6 tests
        `string_element(String,Pos,Char)` with is_special, is_numeric and
        is_alphabetic in turn.  The range INTERPOLATED from kappa2 kernel/
        rdo/RDO.MAC:373-374 (`@jis_special_code_min => 8481; % " "`,
        `@jis_special_code_max => 8567; % "@"`), the special codes of
        RDOCATTR.ESP:1076-1077.  INFERENCE: it fails on anything but an
        integer (MENDELS io_win.esp:103 write/2 tests every term written,
        atoms and strings next); the doit step (2026-12-02)"""
        v = K.deref(m.x[0])
        ok = isinstance(v, int) and not isinstance(v, bool) and 8481 <= v <= 8567
        return m.proceed() if ok else m.fail()

    models[('simpos##character', 'class', 'is_special', 2)] = is_special

    # 2. library_utility's queries (standin/library_utility.esp's head
    # comment has the sources): over kl0's library, ids the atoms
    # pkg##class, in the library's order (OURS)
    def klist(items):
        out = K.NIL
        for x in reversed(items):
            out = K.Cons(x, out)
        return out

    def name_of(m, i, what):
        v = K.deref(m.x[i])
        if isinstance(v, K.Str):
            return v.text
        if isinstance(v, K.Atom):
            return v.name
        raise K.Refusal('unbound argument' if isinstance(v, K.Var) else 'simpos',
                        'library_utility %s: argument %d is %r' % (what, i + 1, v))

    def kind_all(m, i, what):
        v = K.deref(m.x[i])
        if not (isinstance(v, K.Atom) and v.name == 'all'):
            raise K.Refusal('simpos', 'library_utility %s: kind %r (only all is modelled)' % (what, v))

    def packages(m, pattern):
        import fnmatch
        seen = []
        for cid in m.lib.templates:
            p = cid.split('##', 1)[0]
            if p not in seen and fnmatch.fnmatchcase(p, pattern):
                seen.append(p)
        return seen

    def classes(m, pkg, pattern='*'):
        import fnmatch
        return [K.Atom(c) for c in m.lib.templates
                if c.split('##', 1)[0] == pkg and fnmatch.fnmatchcase(c.split('##', 1)[1], pattern)]

    def get_packages_with_wildcard(m):
        pk = [K.Atom(p) for p in packages(m, name_of(m, 0, 'get_packages_with_wildcard/3'))]
        return m.proceed() if m.unify(m.x[1], klist(pk)) else m.fail()

    def get_classes(m):
        kind_all(m, 1, 'get_classes/4')
        ids = classes(m, name_of(m, 0, 'get_classes/4'))
        return m.proceed() if m.unify(m.x[2], klist(ids)) else m.fail()

    def get_classes_with_wildcard(m):
        kind_all(m, 2, 'get_classes_with_wildcard/5')
        ids = classes(m, name_of(m, 0, 'get_classes_with_wildcard/5'),
                      name_of(m, 1, 'get_classes_with_wildcard/5'))
        return m.proceed() if m.unify(m.x[3], klist(ids)) else m.fail()

    def wildcard_string(m):
        """:string(#wildcard, Pattern, Strings, ^Matching) -- the fixed net
        drive (2026-11-30).  The class `wildcard` is lost.  INFERENCE from
        MENDELS's held callers (USAGE): draw_graph.esp line_color/3
        (:1298, `"$e*"` against [the state's name], then `CkEdge = [_]`:
        one string matched), mdl_ckgp.esp ck_systemname/4 (:224, `"sys_*"`,
        then `SystemNm == []`: none matched), sel_search.esp
        select_command/4 (:69-75, a typed pattern against every object's
        name, the list then the names found): the strings of the list
        that the pattern matches, in the list's order.  The matcher is
        OURS: `*` any characters, none included (as the Librarian's
        "name*", "*_type", docs/simpos/subsystems/librarian.md), every
        other character itself (`$` too: draw_graph.esp's "$e*" picks
        the edge states MENDELS names `$e...`, INFERENCE)."""
        import re as _re
        pat = K.deref(m.x[0])
        if not isinstance(pat, K.Str):
            raise K.Refusal('unbound argument' if isinstance(pat, K.Var) else 'simpos',
                            'wildcard string/4: pattern %r' % (pat,))
        rx = _re.compile('^' + '.*'.join(_re.escape(x) for x in pat.text.split('*')) + '$', _re.S)
        out, t = [], K.deref(m.x[1])
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not isinstance(e, K.Str):
                raise K.Refusal('simpos', 'wildcard string/4: %r in the list' % (e,))
            if rx.match(e.text):
                out.append(e)
            t = K.deref(t.args[1])
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('simpos', 'wildcard string/4: the list ends in %r' % (t,))
        return m.proceed() if m.unify(m.x[2], klist(out)) else m.fail()

    models[('simpos##wildcard', 'class', 'string', 4)] = wildcard_string

    def loading_lines(m):
        """:loading_lines(#library_utility, Ids, Lines): OURS helper of
        load/2, the COPY's `Loading <id>...` line per id (ds_bep.esp:1992)"""
        ids, out, t = [], [], K.deref(m.x[0])
        while isinstance(t, K.Cons):
            ids.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        for i in ids:
            # DISC (IFS No.50, 2026-12-09): demo_through_tmp.esp:62 and
            # demo_disp.esp:66 load `[tjbunmyaku##display_window]`, the id
            # written as the term Pkg##Class (read as {##, Pkg, Class}),
            # not the atom; the same id (INFERENCE: librarian.md's
            # `Pkg##Class` form)
            if isinstance(i, K.Vec) and len(i.args) == 3 and \
                    all(isinstance(K.deref(a), K.Atom) for a in i.args) and K.deref(i.args[0]).name == '##':
                i = K.Atom('%s##%s' % (K.deref(i.args[1]).name, K.deref(i.args[2]).name))
            if not isinstance(i, K.Atom):
                raise K.Refusal('simpos', 'library_utility load/2: id %r' % (i,))
            # GOG (2026-12-10): the id is loaded in this session, for
            # library check_class_id/3 (librarian_simpos.py; OURS)
            if not hasattr(m, 'loaded_ids'):
                m.loaded_ids = set()
            m.loaded_ids.add(i.name)
            v = K.Str('')
            v.text = 'Loading %s...' % i.name
            out.append(v)
        return m.proceed() if m.unify(m.x[1], klist(out)) else m.fail()

    # 3. process refute_in/5
    def refute_in(m):
        """:refute_in(Process, Catchers, Obj, Method, Args): the dynamic
        call :Method(Obj, Args...) (class `class`'s refute/3, kl0
        Machine.refute) with a catcher for the events of the classes
        listed (USAGE: shell.md §2.10, kappa2 HLCMNG.ESP:212-222, MENDELS
        esp_device.esp:20-21; the catcher's meaning INFERENCE there).
        OURS: the catchers are not installed, so an event the call raises
        goes on to kl0's own handling, a refusal; none is raised on this
        run's path"""
        method, args, obj = m.x[2], m.x[3], m.x[1]
        m.x[0], m.x[1], m.x[2] = method, args, obj
        return m.refute()

    models[('simpos##process', 'instance', 'refute_in', 5)] = refute_in

    U = 'simpos##library_utility'
    models[(U, 'instance', 'get_packages_with_wildcard', 3)] = get_packages_with_wildcard
    models[(U, 'instance', 'get_classes', 4)] = get_classes
    models[(U, 'instance', 'get_classes_with_wildcard', 5)] = get_classes_with_wildcard
    models[(U, 'class', 'loading_lines', 3)] = loading_lines
    models[(C, 'instance', 'reset', 1)] = reset
    models[(C, 'instance', 'reread', 1)] = reread
    models[(C, 'instance', 'putl', 2)] = putl
    models[(C, 'instance', 'putt', 2)] = putt
    models[(C, 'instance', 'putt', 3)] = putt3
    models[(C, 'instance', 'putt', 4)] = putt4
    models[(C, 'instance', 'size', 2)] = size2
    models[(C, 'instance', 'putb', 3)] = putb3
    models[(C, 'instance', 'gett', 4)] = gett4
    models[(C, 'instance', 'gett', 2)] = gett
    models[(C, 'instance', 'getl', 2)] = getl
