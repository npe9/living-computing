#!/usr/bin/env python3
"""SIMPOS file-system methods the held PSI FEP (pimfep##pimos_directory,
pimfep##pimos_file) sends when PIMOS's file and directory requests are
served from the PSI's own tree (psi/mendels.py's bridge, the FEP store
step, 2026-11-28), as kl0 models (Python): stand-ins, NOT SIMPOS.  The
tree is psi/simpos_fs.py's (OURS); the classes are the stand-ins
psi/standin/directory.esp and binary_file.esp.

Since recreation plan S9 / C4 (2026-12-10) the binary_file write path
(open/3, accessor/2, request_data_size/2, write_data/2, write_next/1) is
no longer modelled here: it is the TR-524 App. A classes in ESP
(standin/binary_file.esp and the eight beside it), and only the
physical file under them (physical_binary_file open/4, read/4, add/4,
write/4: the on-disk side, OURS) is a model.

Every selector and its argument order is the held cells' (each model's
docstring names the call site, `python3 -I psi/fepread/ptfread.py pimfep
pimos_directory` / `pimos_file`); every body is OURS, its meaning
INTERPOLATED from TR-524 PDF p36 (folio 35) Table 3, "Directory Methods
(class directory) :retrieve/c, :make/c, :delete/i, :undelete/i,
:find/i, :expunge/i" (PRINTED, names only) and PDF p9 (folio 8) on
versions.  LABELS has each model's grade.

Representation (OURS): a directory's `entries` are {Name, Node}; a
deleted file is moved to the directory's `deleted` list (TR-524 Table 3
lists undelete beside delete, so a deleted file is kept until an
expunge), and expunge/1 empties that list.
"""
import re

LABELS = {
    ('simpos##physical_binary_file', 'instance', 'open', 4):
        'OURS (the on-disk side under TR-524 App. A; the call PRINTED, local_logical_file do_open/2, PDF p37)',
    ('simpos##physical_binary_file', 'instance', 'add', 4):
        'OURS (the on-disk side; the call PRINTED, local_binary_file do_add/3, PDF p37)',
    ('simpos##physical_binary_file', 'instance', 'write', 4):
        'OURS (the on-disk side; the call INFERENCE, local_binary_file do_write/3)',
    ('simpos##physical_binary_file', 'instance', 'read', 4):
        'OURS (the on-disk side; the call PRINTED, local_binary_file do_read/3, PDF p37)',
    ('simpos##pathname', 'class', 'remote_or_local', 6):
        'INFERENCE (wraps psi/kl0.py pathname_remote_or_local: the fifth argument FullPathname, PRINTED TR-524 '
        'PDF p37 logical_file open/5, bound to a local pathname itself)',
    ('simpos##directory', 'instance', 'find_with_wildcard', 3):
        'INTERPOLATED (selector and order HELD-SOURCE EUODHILOS DB/db1.esp:276-283, 974-985, 1265-1268; '
        'the element {Fname, _} USAGE; the second element the file object OURS; body OURS)',
    ('simpos##directory', 'instance', 'delete_with_wildcard', 3):
        'INTERPOLATED (selector and order HELD, pimos_directory delete/4 @e8-ef; body OURS)',
    ('simpos##directory', 'class', 'delete', 3):
        'INTERPOLATED (selector and order HELD-SOURCE EUODHILOS BUP/bup.esp:163; delete/4 without the full '
        'pathname INFERENCE; body OURS)',
    ('simpos##directory', 'class', 'rename', 5):
        'INTERPOLATED (selector and order HELD-SOURCE EUODHILOS BUP/bup.esp:165; census directory rename/5; '
        'the meaning INFERENCE; the last two arguments unbound OURS; body OURS)',
    ('simpos##directory', 'class', 'delete', 4):
        'INTERPOLATED (selector and order HELD-SOURCE MENDELS path_name.esp:116, retrieve/4\'s order; TR-524 '
        'Table 3 :delete/i; a miss failing INFERENCE; body OURS)',
    ('simpos##directory', 'instance', 'purge', 1):
        'INTERPOLATED (selector and order HELD-SOURCE kappa2 utility/tool/KAPPA_PURGE.ES:21 '
        '`:purge(Directory)`; the meaning RECONSTRUCTED-FROM-MANUAL TM-401 PDF p11 (folio 10) (7): of the files '
        'in the remote side\'s current directory, every same-name file but the latest version erased; the same on '
        'a local directory INFERENCE; TR-524 PDF p9: versions kept until the user purges them; body OURS)',
    ('simpos##directory', 'instance', 'purge', 2):
        'INTERPOLATED (selector USAGE cbcdss analyzer.esp:745-748: a dictionary written again, then '
        '`:purge(Dir,Obj!pred_name)`; the meaning INFERENCE, purge/1 for the files of one name; body OURS)',
    ('simpos##directory', 'instance', 'remove', 3):
        'INTERPOLATED (selector and arguments HELD, pimos_file remove/2 @1e4-1ea; the meaning INFERENCE from '
        'write_open/4, which makes the file again after it; body OURS)',
    ('simpos##directory', 'instance', 'expunge', 1):
        'INTERPOLATED (selector HELD, pimos_directory expunge/3 @13f-142; TR-524 Table 3 :expunge/i; body OURS)',
    ('simpos##directory', 'class', 'parent_directory', 5):
        'INTERPOLATED (selector HELD, pimos_file open_file/4 @360; DirPath HELD-SOURCE cil ds_bep.esp:3116; '
        'Dir and It INFERENCE from remove/2; body OURS)',
    ('simpos##binary_file', 'class', 'make_only', 3):
        'INTERPOLATED (selector HELD, pimos_file write_open/4 @3f9; kappa2 BCKFIF.ESP:1501; failing on a taken '
        'name INFERENCE; body OURS)',
    ('simpos##binary_file', 'instance', 'close', 1):
        'INTERPOLATED (selector HELD, pimos_file close/2 @232; kappa2 SRVCNF.ESP:409; body OURS)',
    ('simpos##binary_file', 'instance', 'owner_name', 2):
        'INTERPOLATED (selector HELD, pimos_file get_describe_info/2 @3ab; the user OURS)',
    ('simpos##binary_file', 'instance', 'update_user_name', 2):
        'INTERPOLATED (selector HELD, pimos_file get_describe_info/2 @3af; the user OURS)',
    ('simpos##binary_file', 'instance', 'creation_date', 2):
        'INTERPOLATED (selector HELD, pimos_file get_describe_info/2 @3b3; the date OURS)',
    ('simpos##binary_file', 'instance', 'modification_date', 2):
        'INTERPOLATED (selector HELD, pimos_file get_describe_info/2 @3bc; the date OURS)',
    ('simpos##date_time', 'instance', 'get_string', 3):
        'INTERPOLATED (selector HELD, pimos_file get_describe_info/2 @3b8; the form INFERENCE from PIMOS\'s '
        'reader, fileutil.kl1:31-58)',
    ('simpos##time', 'instance', 'get_string', 2):
        'INTERPOLATED (selector USAGE KNOV kvs.esp:145-147; the form HH:MM:SS PRINTED manual.j Fig. 4-11 '
        '(ＨＨ：ＭＭ：ＳＳ); body OURS)',
    ('simpos##binary_file', 'instance', 'link_counter', 2):
        'INTERPOLATED (selector HELD, pimos_file get_describe_info/2 @3c5; the count OURS)',
    ('simpos##standard_input_file', 'instance', 'getb', 3):
        'INTERPOLATED (selector and order HELD, pimos_file getb/4 @25f; body OURS)',
    ('simpos##standard_input_file', 'instance', 'getl', 2):
        'INTERPOLATED (selector HELD-SOURCE MENDELS mdl_check.esp:100; the line without its newline INFERENCE; '
        'body OURS)',
    ('simpos##standard_input_file', 'instance', 'end_of_input', 1):
        'INTERPOLATED (selector HELD, pimos_file getb/4 @240; the term reading kl0 Machine.input_end; the two '
        'readings OURS)',
    ('simpos##standard_output_file', 'class', 'create', 3):
        'INTERPOLATED (selector and order HELD-SOURCE MENDELS interf.esp:39, med_util.esp:120; a new version '
        'INFERENCE from TR-524 PDF p9, owner-confirmed 2026-11-30; a missing parent failing INFERENCE from the callers\' next clauses; '
        'body OURS)',
    ('simpos##standard_output_file', 'instance', 'putl', 2):
        'INTERPOLATED (selector HELD-SOURCE MENDELS interf.esp:47; the newline BEFORE the line KNOWN-PLAINTEXT, '
        'the held example*.mdl; none on an empty file INFERENCE; body OURS)',
    ('simpos##standard_output_file', 'instance', 'putl', 1):
        'INTERPOLATED (selector HELD-SOURCE MENDELS interf.esp:53; an empty line, as putl(Out, "") INFERENCE; '
        'body OURS)',
    ('simpos##standard_output_file', 'instance', 'putt', 2):
        'INTERPOLATED (selector HELD-SOURCE MENDELS med_util.esp:171; the text KNOWN-PLAINTEXT from the held '
        'example*.med, simpos_files.unparse; body OURS)',
    ('simpos##standard_output_file', 'instance', 'putt', 3):
        'INTERPOLATED (selector HELD-SOURCE desq compp4t.esp:222, 2026-12-27; INFERENCE putt/4 without VarsOut; '
        'body OURS)',
    ('simpos##standard_output_file', 'instance', 'putt', 4):
        'INTERPOLATED (selector and form HELD-SOURCE MENDELS cpro_sys.esp:31, window.md §2.4; the named '
        'variables KNOWN-PLAINTEXT the held mendels/tree.key; an unnamed variable `A` KNOWN-PLAINTEXT the held '
        'example*.kl1, the names after it INFERENCE; the table\'s entries INFERENCE/OURS; body OURS)',
    ('simpos##standard_output_file', 'instance', 'putb', 3):
        'INTERPOLATED (selector and order HELD-SOURCE MENDELS cpro_sys.esp:33; the first Len characters, no '
        'newline, INFERENCE from window.md :447 USAGE and the callers; body OURS)',
    ('simpos##standard_output_file', 'instance', 'putc', 2):
        'INTERPOLATED (selector HELD-SOURCE MENDELS cpro_sys.esp:32, :242; one character PRINTED Giho 8609 p20; '
        'body OURS)',
    ('simpos##standard_output_file', 'instance', 'close_output', 1):
        'INTERPOLATED (selector HELD-SOURCE MENDELS interf.esp:26; written out on close INFERENCE, window.md '
        ':1663 USAGE, owner-confirmed 2026-11-30; body OURS)',
    ('simpos##file_utility', 'class', 'copy', 3):
        'INTERPOLATED (selector and order HELD-SOURCE MENDELS register.esp mv_file_to_TEMP/3, cal-esp '
        'cal2.12/file.esp:304 and its comment; a new version of To INFERENCE as create/3; a missing source '
        'failing INFERENCE; the list form not stood in; body OURS)',
}


def wildcard_match(pattern, name, version):
    """NAME (with VERSION) matches PATTERN: `*` any run of characters, a
    trailing `.N` a version (OURS: no held text gives SIMPOS's wildcard
    syntax; `*` is what PIMOS's own ls sends, docs/fep_services.md 2.3)."""
    import fnmatch
    parts = pattern.split('.')
    want = None
    if len(parts) >= 3 and parts[-1].isdigit():
        pattern, want = '.'.join(parts[:-1]), int(parts[-1])
    elif len(parts) >= 3 and parts[-1] == '*':
        # any version: "*.sme.*" lists flow.sme (HELD-SOURCE USAGE sme, IFS,
        # 2026-12-27, sm_filesec.esp:37 find_with_wildcard/3, which must
        # find the `….sme` files sme.doc has the user save; INFERENCE)
        pattern = '.'.join(parts[:-1])
    if want is not None and want != version:
        return False
    return fnmatch.fnmatchcase(name, pattern.replace('[', '[[]').replace('?', '[?]'))


# the rest may be two-byte characters: KNOWN-PLAINTEXT (cbcdss, IFS No.69,
# 2026-12-27): the held Aircon6.anal, written by analyzer.esp's putt/2, has
# `f11<kanji>...`, `p<kanji>...` bare (3,000-odd names) and quotes only the
# names with `=`, `>`, `<` in them and the functor `'[]'`.  _TWO: a two-byte
# character as kl0 writes it, `<hhhh>`, or itself
_TWO = r'<[0-9a-f]{4}>|[^\x00-\x7f]'
PUTT_NAME = re.compile(r'^[a-z](%s|[A-Za-z0-9_$])*$' % _TWO)
PUTT_SYMBOL = re.compile(r'^[-+*/\\^<>=~:.?@#&]+$')
# a name whose first character is a two-byte JIS character (kl0 writes it
# <hhhh>, asm/ptfdump.py ch), the rest two-byte characters or ASCII
# letters, digits and `_`, is written bare.  KNOWN-PLAINTEXT (txtstrct,
# IFS No.49, 2026-12-08): the held 1002_2.init, written by
# make_wmdat.esp's putt/2, has `stype0 = 叙述文;`, `[、,kigou,E]`,
# `[「,kigou,A]` bare and `'ヘルス・リスナー(上手な聴き役)'` (ASCII
# brackets in it) quoted; a two-byte character then ASCII is INFERENCE
PUTT_JIS = re.compile(r'^(%s)(%s|[A-Za-z0-9_])*$' % (_TWO, _TWO))


def bare_atom(name):
    """putt/2 writes the atom NAME without quotes"""
    return bool(PUTT_NAME.match(name) or PUTT_SYMBOL.match(name) or PUTT_JIS.match(name))


# the operators putt/2 writes as operators (CHAL, IFS No.15, 2026-12-08):
# the system operators a pool starts with (psi/esp_reader.py SYSTEM_OPS,
# the ESP manual's table, PRINTED program-e.tex:7816-7852, with the
# 700-level comparisons, INFERENCE), {name: {kind: (priority, type)}}.
# Not `,` (written by unparse itself, KNOWN-PLAINTEXT) and not `|`.
_WRITE_OPS = None


def write_ops():
    global _WRITE_OPS
    if _WRITE_OPS is None:
        import esp_reader
        ops = {}
        for name, typ, pr in esp_reader.SYSTEM_OPS:
            if name in (',', '|'):
                continue
            ops.setdefault(name, {})[esp_reader.kind_of(typ)] = (pr, typ)
        _WRITE_OPS = ops
    return _WRITE_OPS


SYMBOL_CHARS = set('+-*/\\^<>=~:.?@#&$`')


CELL_NAME = re.compile(r'<[0-9a-f]{4}>$')


def comma_term(K, t):
    t = K.deref(t)
    return (isinstance(t, K.Vec) and len(t.args) == 3
            and getattr(K.deref(t.args[0]), 'name', None) == ',')


def joined(*parts):
    """PARTS written one after another, a space between two that would
    otherwise read as one token (two symbol characters, or two name
    characters, meeting; OURS).  Two two-byte cells, written `<hhhh>`, meet
    as `>` and `<`, so they too are parted: `⇒ ○` as printed (SCREENSHOT
    FGCS'92 demo 18, unparse below)"""
    out = ''
    for x in parts:
        if out and x and ((out[-1] in SYMBOL_CHARS and x[0] in SYMBOL_CHARS)
                          or ((out[-1].isalnum() or out[-1] == '_') and (x[0].isalnum() or x[0] == '_'))):
            out += ' '
        out += x
    return out


def unparse(K, t, prec=1200, who='standard_output_file', names=None, ops=None, quote=True):
    """The text standard_output_file putt/2 writes for T.  KNOWN-PLAINTEXT
    (the held files MENDELS's save_file/7 wrote, med_remake.esp:411-418,
    `:putt(File, SaveData)` then `:putt(File, '.')`: the archive's
    mendels/example1.med, example2.med, example3.med, e.g. example3.med
    whole: `[(mid,1,outmethod,[],[],[],[],["true |","true;"],normal)],
    [""],[],[].`): no spaces; the comma term written infix, bare at the
    top and in parentheses as a list element; strings in double quotes;
    the atom `.` bare, right after the term; no newline.  INFERENCE: the
    comma's priority 1000 xfy and an argument's 999 (Prolog's, as
    psi/esp_reader.py reads it), so `(a,b)` is bracketed exactly where a
    reader needs it; a symbol-character atom bare (the `.` above).
    KNOWN-PLAINTEXT too (MENDELS's next gaps, owner decision 2026-11-30,
    "Do recommended"): the held mendels/example1-3.save, read by
    psi/esp_reader.py and written back by this function, are their own
    text byte for byte (test_mendels_drive.py test_putt_save): a
    negative integer `-N` (`(0,-1)`), a vector whose first element is
    not an atom `{..}` (`{"** empty **",common,empty,"",off}`), a tuple
    as a bracketed comma term inside a list.  The .save files end with
    no `.`; which MENDELS predicate wrote them is not located in the
    held source (their eight-element body is data_io.esp save_data/2's,
    :117-124), so that their writer was putt/2 is INFERENCE from the
    layout, which is the .med files'.
    OURS: other atoms quoted with '' unless a plain name (or a two-byte
    name, bare_atom); a compound (a vector whose first element is an
    atom) F(A,..); anything else refuses.
    OPS (CHAL, 2026-12-08): the operators written as operators, as
    write_ops() gives them; None is write_ops() (psi/apps_simpos.py
    term_text/4 adds a window's own pool).
    NAMES (putt/4, MENDELS's census-30 seed 40, 2026-12-01): [(Var,
    name)], a variable in it written as its name, KNOWN-PLAINTEXT the held
    mendels/tree.key (`[(root,N0),[]]`, key_tree.esp save_tree2/4's
    writeq/4 with the table get_variable/5 made); other variables `_`.
    Without NAMES (putt/2), a variable occurring more than once in T is
    named, `A`, `B`, ... as putt/4 names (putt_names): CHAL (IFS No.15,
    2026-12-08) writes the clauses it generates with standard_io_buffer
    putt/2 (translate.esp:198-201 `:putt(Out,(Meth :- Pre))`, Meth and Pre
    sharing their arguments) and catalogues the buffer as a class
    (control.esp consult/1), so SIMPOS's putt/2 kept shared variables
    apart from `_` (INFERENCE from that use; the names OURS).
    txtstrct (IFS No.49, 2026-12-08): every variable is named, a
    singleton too, `A`, `B`, ... in the order of first occurrence, anew
    for each putt/2: KNOWN-PLAINTEXT, the held 1002_2.init, which
    make_wmdat.esp wrote with putt/2 a line at a time
    (`[[[ジョギング,meisi,A],[中,meisi,B],[の,kakuj,C]],`, the next line
    `[[突然,fukus,A],...`).  Before, a singleton was `_` (OURS)."""
    if names is None:
        names = putt_names(K, t, [])
    t = K.deref(t)
    if isinstance(t, K.Var):
        for v, name in names or ():
            if v is t:
                return name
        return '_'
    if isinstance(t, bool):
        raise K.Refusal('simpos', '%s putt/2 of %r' % (who, t))
    if isinstance(t, int):
        # int(t): a kl0 SlotConstant (an integer a slot's template put
        # there) is written as its value, not its repr (the edit-the-
        # expanded-object step, 2026-12-01: the numbers restore_data/2
        # gives example1.save's records, written back)
        return str(int(t))
    if isinstance(t, K.Str):
        return '"%s"' % t.text.replace('"', '""')
    if isinstance(t, K.Flt):
        # GRAPE (fuzclust, 2026-12-12): a floating-point number, written in
        # the ESP manual's notation, `integer.decimal^exponent` (PRINTED,
        # ESPtex.tar.Z program-e.tex:256-258, as psi/esp_reader.py reads
        # it): sender.grape putt/2 of a similarity, 0.5, read back by
        # rcver.grape's gett/2 through the loopback.  OURS: the fewest
        # digits that read back as the same single-precision word; an
        # addition (before, a refusal)
        return float_text(K, t)
    if isinstance(t, K.Atom):
        if t is K.NIL or t.name == '[]':
            return '[]'
        if bare_atom(t.name) or not quote:
            # QUOTE False (KNOV, 2026-12-09): pmacs_window unquote_atom/1
            # (standin/pmacs_window.esp) writes every atom bare
            return t.name
        return "'%s'" % t.name.replace("'", "''")
    if isinstance(t, K.Cons):
        items = []
        while isinstance(t, K.Cons):
            items.append(unparse(K, t.args[0], 999, who, names, ops, quote))
            t = K.deref(t.args[1])
        tail = '' if (isinstance(t, K.Atom) and t.name == '[]') else '|' + unparse(K, t, 999, who, names, ops, quote)
        return '[%s%s]' % (','.join(items), tail)
    if isinstance(t, K.Vec):
        el = [K.deref(e) for e in t.args]
        if len(el) == 3 and isinstance(el[0], K.Atom) and el[0].name == ',':
            s = '%s,%s' % (unparse(K, el[1], 999, who, names, ops, quote), unparse(K, el[2], 1000, who, names, ops, quote))
            return s if prec >= 1000 else '(%s)' % s
        if len(el) in (2, 3) and isinstance(el[0], K.Atom) and el[0].name in (ops or write_ops()):
            # an operator term written with its operator (CHAL, 2026-12-08:
            # translate.esp writes the clauses it makes with putt/2 and
            # putt/3, `(Meth :- Pre)`, `bool:(X = Y)`, and the Librarian
            # reads them back as a class; before, `':-'(H,B)`).  INFERENCE:
            # SIMPOS's putt/2 wrote operators as a reader reads them (the
            # .cal round trip needs it); the spacing OURS (joined)
            d = (ops or write_ops())[el[0].name]
            f = el[0].name
            if len(el) == 3 and 'infix' in d:
                pr, typ = d['infix']
                lp = pr if typ[0] == 'y' else pr - 1
                rp = pr if typ[-1] == 'y' else pr - 1
                s = joined(unparse(K, el[1], lp, who, names, ops, quote), f, unparse(K, el[2], rp, who, names, ops, quote))
                return s if prec >= pr else '(%s)' % s
            if len(el) == 2 and 'prefix' in d:
                pr, typ = d['prefix']
                a = unparse(K, el[1], pr if typ == 'fy' else pr - 1, who, names, ops, quote)
                if a[:1] == '(' and CELL_NAME.match(f) and not comma_term(K, el[1]):
                    # a two-byte operator before a bracketed operator term:
                    # one pair of brackets after a space, SCREENSHOT
                    # FGCS'92 demo 18 (92jDEMO18.pdf p4), on its 16-dot
                    # cells: `□ (append_datas⇒ ○ (¬renew_DB∪find_c`
                    # (the MENDELS formula step, 2026-12-27); the ASCII
                    # ones below keep the OURS second pair
                    s = '%s %s' % (f, a)
                elif a[:1] == '(' or f in ('-', '+') and a[:1].isdigit():
                    # f((A)): a functor right before `(` reads as one
                    # (`public (a,b)` would read as public/2), and `-1` as
                    # a number
                    s = '%s(%s)' % (f, a)
                else:
                    s = joined(f, a)
                return s if prec >= pr else '(%s)' % s
            if len(el) == 2 and 'postfix' in d:
                # a postfix operator term, `Clause;` (EUODHILOS, IFS No.28,
                # 2026-12-10: its parser generator writes each clause of
                # the class it makes with `:putt(Oclass,{(;),Clause})`,
                # BUP/bup.esp:1846, :1866, :1946, and catalogues the file;
                # `;` is the system's xf 1150 operator, the clause end).
                # INFERENCE, as the prefix case; before, `';'(..)`
                pr, typ = d['postfix']
                a = unparse(K, el[1], pr if typ == 'yf' else pr - 1, who, names, ops, quote)
                s = joined(a, f)
                return s if prec >= pr else '(%s)' % s
        if len(el) > 1 and isinstance(el[0], K.Atom):
            # the vector {[],[],[]} too: KNOWN-PLAINTEXT, the held
            # Aircon6.anal's `synchroInfo('[]'([],[]))` for the held
            # Aircon6.a_save's three empty lists (cbcdss, 2026-12-27)
            f = '[]' if el[0] is K.NIL else el[0].name
            # a functor that is not a plain name is quoted, `'::'(a,b)`
            # (OURS, 2026-11-30: no held file shows one; written bare,
            # psi/esp_reader.py cannot read it back, and standard_io_buffer
            # putt/2 then gett/2 round-trip MENDELS's terms, e.g. PIMOS's
            # loaded_library(normal([mendel::example1, ...])))
            # (a name of two-byte characters is plain: KNOWN-PLAINTEXT, the
            # held Aircon6.anal, cbcdss 2026-12-27)
            fs = f if PUTT_NAME.match(f) or PUTT_JIS.match(f) or not quote else "'%s'" % f.replace("'", "''")
            return '%s(%s)' % (fs, ','.join(unparse(K, e, 999, who, names, ops, quote) for e in el[1:]))
        return '{%s}' % ','.join(unparse(K, e, 999, who, names, ops, quote) for e in el)
    if isinstance(t, K.Instance):
        # utter (IFS No.48, 2026-12-09): an object, `$` and its class's
        # name without the package, as the debugger's Variable Window
        # writes one (SCREENSHOT TM-134 PDF p68, p71 `Cyc =
        # $hypocycloid_drawer, Proc = $process;`; kl0.py
        # debugger_variable_lines).  INFERENCE that putt/2 wrote an object
        # so too: the held tour##tt_top_level dialogue/3 prints its
        # utterances, which hold tour##node objects, with :print(
        # #tt_window_manager,dialogue,Utter) (utter source/Tour/
        # tour_top.esp, putt/2 in MAN.esp print/3).  Before, a refusal.
        return '$' + t.cid.split('##', 1)[-1]
    if isinstance(t, K.ClassRef):
        # EUODHILOS (2026-12-28): a class object, `#symbolizer`, as it is read
        # and as an object above is written.  HELD-SOURCE that it must read
        # back: the parser generator writes, for a character range `"a"-"z"`,
        # a clause with `:list_to_string(#symbolizer,[Z],StringZ)` by putt/2
        # (BUP/bup.esp:1675, :1866) and catalogues the class; TR-886's first
        # syntax (folio 9, Figure 6) has such ranges.  INFERENCE that the
        # package is left out.  Before, a refusal
        return '#' + t.cid.split('##', 1)[-1]
    raise K.Refusal('simpos', '%s putt/2 of %r' % (who, t))


def float_text(K, t):
    """the Flt T as `integer.decimal` or `integer.decimal^exponent`, the
    fewest significant digits that read back as T's word (OURS)"""
    v = t.value
    for p in range(1, 10):
        m, _, e = ('%.*e' % (p - 1, v)).partition('e')
        if K.Flt.of(float('%se%s' % (m, e))).bits == t.bits:
            break
    e = int(e)
    if '.' not in m:
        m += '.0'
    if -5 <= e < 8:
        s = '%.*f' % (max(1, len(m.split('.')[1].rstrip('0')) - e), float(m + 'e%d' % e))
        s = s.rstrip('0')
        return s + '0' if s.endswith('.') else s
    return '%s^%d' % (m, e)


def putt_names(K, term, names, only_repeated=False):
    """[(Var, name)] for the variables of TERM that NAMES [(Var, name)]
    does not name, in the order putt writes them: `A`, `B`, ... `Z`, then
    `A1` ..., skipping a name NAMES has (putt/4's naming; install()'s
    putt4_names gives the labels).  ONLY_REPEATED (CHAL, IFS No.15,
    2026-12-08; standard_io_buffer putt/2, psi/mendels_simpos.py): only
    the variables that occur more than once in TERM are named, so a
    singleton is still written `_`."""
    taken = {n for _v, n in names}
    known = [v for v, _n in names]
    found, count, todo = [], [], [term]
    while todo:
        t = K.deref(todo.pop())
        if isinstance(t, K.Var):
            if any(t is v for v in known):
                continue
            for k, v in enumerate(found):
                if t is v:
                    count[k] += 1
                    break
            else:
                found.append(t)
                count.append(1)
        elif isinstance(t, (K.Cons, K.Vec)):
            todo.extend(reversed(t.args))
    out, i = [], 0
    for var, n in zip(found, count):
        if only_repeated and n < 2:
            continue
        while True:
            name = chr(ord('A') + i % 26) + (str(i // 26) if i >= 26 else '')
            i += 1
            if name not in taken:
                break
        out.append((var, name))
    return out


def install(models, K):
    """Add the file-system models to kl0's SIMPOS_MODELS.  A send's
    arguments are in m.x[0..] after the receiver, the receiver last
    (OBSERVED: delete_with_wildcard/3's Wildcard in x[0], Dir in x[2])."""

    def directory(m, i):
        d = K.deref(m.x[i])
        if not isinstance(d, K.Instance) or d.cid != 'simpos##directory':
            raise K.Refusal('simpos', 'directory: receiver %r' % (d,))
        return d

    def string_arg(m, i, what):
        s = K.deref(m.x[i])
        if not isinstance(s, K.Str):
            raise K.Refusal('unbound argument' if isinstance(s, K.Var) else 'simpos',
                            'directory %s of %r' % (what, s))
        return s.text

    def items(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        return out

    def as_list(xs):
        out = K.NIL
        for x in reversed(xs):
            out = K.Cons(x, out)
        return out

    def delete_with_wildcard(m):
        """:delete_with_wildcard(Dir, Wildcard, Deleted).  HELD call site:
        pimos_directory delete/4 @e8-ef (PIMOS's 231, docs/fep_services.md
        2.3): Dir the device's directory_object, Wildcard the message's
        string, then `Deleted \\== []` (blt 65) before the reply {Id, 1}:
        a delete that matches nothing fails, and the device answers 5
        (as_pimos_device refute/3's second clause).  OURS: the files whose
        name matches (wildcard_match) are moved from the entries to the
        directory's deleted list, and Deleted is the list of them; a
        directory is not deleted (INFERENCE: TR-524 Table 3's delete is a
        file's)."""
        d = directory(m, 2)
        pat = string_arg(m, 0, 'delete_with_wildcard/3 wildcard')
        keep, gone = [], []
        for e in items(m.get_slot(d, 'entries')):
            node = K.deref(e.args[1])
            name = K.deref(e.args[0]).text
            if node.cid == 'simpos##binary_file' and wildcard_match(pat, name, m.get_slot(node, 'version')):
                gone.append(e)
            else:
                keep.append(e)
        if gone:
            m.set_slot(d, 'entries', as_list(keep))
            old = m.get_slot(d, 'deleted')
            m.set_slot(d, 'deleted', as_list(gone + (items(old) if isinstance(K.deref(old), K.Cons) else [])))
        return m.proceed() if m.unify(m.x[1], as_list([K.deref(e.args[1]) for e in gone])) else m.fail()

    def find_with_wildcard(m):
        """:find_with_wildcard(Dir, Wildcard, ^Files) -- EUODHILOS
        (2026-12-10).  HELD-SOURCE call sites: DB/db1.esp read_derived_rule/3
        (:276-283, "*.drv"), read_proof/3 (:974-985, "*.prf"), read_theorem
        (:1265-1268, "*.thm" and "*.thmn"): Dir from retrieve/4 on
        ras:THEORY>Name, each element taken as {Fname, _} with Fname a file
        name (`:ident(#name,Fname,Name)`, `:append(#pathname,Dir,Fname,F)`).
        OURS: the files whose name matches (wildcard_match), newest version
        once each, in the entries' order; the second element is the file
        object (not evidenced); [] when none matches."""
        d = directory(m, 2)
        pat = string_arg(m, 0, 'find_with_wildcard/3 wildcard')
        seen, out = set(), []
        for e in items(m.get_slot(d, 'entries')):
            node = K.deref(e.args[1])
            name = K.deref(e.args[0]).text
            if node.cid == 'simpos##binary_file' and name not in seen and \
                    wildcard_match(pat, name, m.get_slot(node, 'version')):
                seen.add(name)
                out.append(K.Vec([K.Str(name), node]))
        return m.proceed() if m.unify(m.x[1], as_list(out)) else m.fail()

    def class_delete(m):
        """:delete(#directory, Obj, Pathname, FullPathname) -- the MENDELS
        drives (2026-11-30).  HELD-SOURCE call site: MENDELS path_name.esp
        delete_path_name/2 (:115-121, from med_remake under garnet):
        `:delete(#directory,Obj,Path,Full_path)`, then the file's
        directory retrieved and :expunge(Obj2) sent to it; its second
        clause `delete_path_name(_,_):-!` takes a failure.  The order is
        retrieve/4's (kl0.py directory_retrieve, TR-524 App. A); delete is
        a file's (TR-524 PDF p36 Table 3 :delete/i, PRINTED name only).
        OURS: the file Pathname names (as retrieve/4 finds it) moved from
        its directory's entries to its deleted list, as
        delete_with_wildcard/3; Obj the file, FullPathname its full name.
        A miss fails (INFERENCE, as retrieve/4's); a directory is refused
        loudly (not stood in)."""
        path = string_arg(m, 1, 'delete/4 pathname')
        return class_delete_path(m, path, m.x[0], m.x[2])

    def class_delete_path(m, path, obj, fullv):
        """delete/4's and delete/3's work: PATH's file moved to its
        directory's deleted list; OBJ unified with it, FULLV (if any) with
        its full name"""
        node = m.fs_lookup(root(m), path, 0)
        if node is None:
            return m.fail()
        if node.cid != 'simpos##binary_file':
            raise K.Refusal('simpos', 'directory delete/4 of %r: not a file (a directory is not stood in)' % path)
        full = m.get_slot(node, 'full_name').text
        d = m.fs_walk(root(m), full.rsplit('>', 1)[0][1:])
        keep, gone = [], []
        for e in items(m.get_slot(d, 'entries')):
            (gone if K.deref(e.args[1]) is node else keep).append(e)
        m.set_slot(d, 'entries', as_list(keep))
        old = m.get_slot(d, 'deleted')
        m.set_slot(d, 'deleted', as_list(gone + (items(old) if isinstance(K.deref(old), K.Cons) else [])))
        v = K.Str('')
        v.text = full
        return m.proceed() if (m.unify(obj, node) and (fullv is None or m.unify(fullv, v))) else m.fail()

    def class_delete3(m):
        """:delete(#directory, ^Obj, Pathname) -- EUODHILOS (2026-12-10).
        HELD-SOURCE call sites: BUP/bup.esp:163, :1056, :1234
        `( :delete(#directory,_,Fname11),! ; !)` (the old .bak of a
        generated parser class, before rename/5 makes the .esp the .bak).
        INFERENCE: delete/4 without the full pathname (class_delete
        above); a miss fails."""
        path = string_arg(m, 1, 'delete/3 pathname')
        return class_delete_path(m, path, m.x[0], None)

    def class_rename(m):
        """:rename(#directory, From, To, _, _) -- EUODHILOS (2026-12-10).
        HELD-SOURCE call sites: BUP/bup.esp:165, :1058, :1236 `(
        :rename(#directory,Fname1,Fname11,_,_),! ; !)`, the generated
        parser class's .esp kept as .bak before a new one is written.  The
        selector is in the census (directory rename/5, euod and cil).
        INFERENCE: the file From is given the name To (its last
        component), in the directory To names (the same one on every held
        call); the two last arguments are not used by any held caller and
        are left unbound (OURS).  A miss fails."""
        src = string_arg(m, 0, 'rename/5 from')
        dst = string_arg(m, 1, 'rename/5 to')
        node = m.fs_lookup(root(m), src, 0)
        if node is None or node.cid != 'simpos##binary_file':
            return m.fail()
        full = m.get_slot(node, 'full_name').text
        d = m.fs_walk(root(m), full.rsplit('>', 1)[0][1:])
        new = dst.rsplit('>', 1)[-1].split(':')[-1]
        keep = [e for e in items(m.get_slot(d, 'entries')) if K.deref(e.args[1]) is not node]
        dfull = m.get_slot(d, 'full_name').text
        m.set_slot(node, 'name', K.Str(new))
        m.set_slot(node, 'full_name', K.Str('%s>%s.%d' % (dfull, new, m.get_slot(node, 'version'))))
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(new), node]), as_list(keep)))
        return m.proceed()

    def purge(m):
        """:purge(Dir) (2026-12-14, LABELS).  Each name's binary files in
        Dir but its newest version are taken out of the directory for good
        (抹消, not the deleted list: TM-401's purge, beside its separate
        expunge of deleted files).  A directory entry is kept.  OURS: a
        file with no version counts as version 0."""
        purged(m, directory(m, 0), None)
        return m.proceed()

    def purge2(m):
        """:purge(Dir, Name) (cbcdss, 2026-12-27, LABELS): purge/1 for the
        files of that name only."""
        purged(m, directory(m, 1), string_arg(m, 0, 'purge/2 name'))
        return m.proceed()

    def purged(m, d, only):
        es = items(m.get_slot(d, 'entries'))
        newest = {}
        for e in es:
            x = K.deref(e.args[1])
            if isinstance(x, K.Instance) and x.cid == 'simpos##binary_file':
                n, v = K.deref(e.args[0]).text, K.deref(m.get_slot(x, 'version'))
                v = v if isinstance(v, int) else 0
                if n not in newest or v > newest[n][0]:
                    newest[n] = (v, x)
        keep = [e for e in es if not (isinstance(K.deref(e.args[1]), K.Instance)
                                      and K.deref(e.args[1]).cid == 'simpos##binary_file')
                or only is not None and K.deref(e.args[0]).text != only
                or newest[K.deref(e.args[0]).text][1] is K.deref(e.args[1])]
        m.set_slot(d, 'entries', as_list(keep))

    def remove(m):
        """:remove(Dir, It, _) (cbcdss, 2026-12-27, LABELS): PIMOS writes a
        file whose name is taken (`unload` of the same network again).  HELD
        call site: pimos_file remove/2 @1e4-1ea, Dir and It
        parent_directory/5's (It the file's pathname), the third argument
        not looked at; write_open/4 then sends make_only/3 again, which must
        find the name free.  OURS: every version of the name goes to the
        directory's deleted list, as delete_with_wildcard/3's, and the third
        argument is the list of the files.  No such file: fails."""
        d = directory(m, 2)
        base = string_arg(m, 0, 'remove/3 name').rsplit('>', 1)[-1]
        es = items(m.get_slot(d, 'entries'))
        gone = [e for e in es if K.deref(e.args[0]).text == base
                and K.deref(e.args[1]).cid == 'simpos##binary_file']
        if not gone:
            return m.fail()
        m.set_slot(d, 'entries', as_list([e for e in es if e not in gone]))
        old = K.deref(m.get_slot(d, 'deleted'))
        m.set_slot(d, 'deleted', as_list(gone + (items(old) if isinstance(old, K.Cons) else [])))
        return m.proceed() if m.unify(m.x[1], as_list([K.deref(e.args[1]) for e in gone])) else m.fail()

    def expunge(m):
        """:expunge(Dir).  HELD call site: pimos_directory expunge/3
        @13f-142 (PIMOS's 235), then the reply {Id, 1}.  OURS: the deleted
        list emptied (the files are gone for good)."""
        d = directory(m, 0)
        m.set_slot(d, 'deleted', K.NIL)
        return m.proceed()

    def root(m):
        r = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        if not isinstance(r, K.Instance):
            raise K.Refusal('simpos', 'directory: no file system is mounted')
        return r

    def split(m, path, what):
        """An absolute PATH -> (its parent directory or None, the last name)."""
        if not path.startswith('>') or path == '>' or path.endswith('>'):
            raise K.Refusal('simpos', '%s of %r: not an absolute file pathname (OURS: no other '
                            'form is stood in)' % (what, path))
        d, base = path.rsplit('>', 1)
        return m.fs_walk(root(m), d[1:]), base

    def parent_directory(m):
        """:parent_directory(#directory, Path, Dir, It, DirPath).  HELD
        call sites: pimos_file open_file/4 @359-360 (a write or append
        open) and cil ds_bep.esp:3116 (HELD-SOURCE:
        `:parent_directory(#directory,Parent,_,_,Directory)`, then
        `:append(#string,[Directory,">",File_name],Pathname)`: DirPath is
        the directory's pathname).  The other two by their held uses,
        OBSERVED with this model (the FEP store step): It is what
        write_open/4 compares with the atom `root` (@3ed-3f0) and what its
        remove/2 gives :retrieve(#directory, X, It, Full) as the pathname
        (@1d9-1de), before is_directory/1 of X (a directory is not
        removed) and `:remove(Dir, It, _)` (@1e4-1ea, Dir the receiver:
        sent to anything else it refuses, OBSERVED); so Dir is the
        directory object holding the file and It the file's pathname
        (INFERENCE from those uses; the atom `root`, for a Path naming the
        root itself, is never given here, OURS).  A parent that does not
        exist fails (the open is answered 5)."""
        path = K.deref(m.x[0])
        if not isinstance(path, K.Str):
            raise K.Refusal('unbound argument' if isinstance(path, K.Var) else 'simpos',
                            'directory parent_directory/5 of %r' % (path,))
        d, base = split(m, path.text, 'directory parent_directory/5')
        if d is None or d.cid != 'simpos##directory':
            return m.fail()
        full = m.get_slot(d, 'full_name').text
        ok = (m.unify(m.x[1], d) and m.unify(m.x[2], K.Str(path.text))
              and m.unify(m.x[3], K.Str(full)))
        return m.proceed() if ok else m.fail()

    def entries_named(m, d, name):
        return [K.deref(e.args[1]) for e in items(m.get_slot(d, 'entries'))
                if K.deref(e.args[0]).text == name]

    def make_only(m):
        """:make_only(#binary_file, File, Path).  HELD call sites:
        pimos_file write_open/4 @3f5-3f9 and @407-40c (the second after
        remove/2 when the first fails), append_open/4; kappa2 BCKFIF.ESP
        :1501 (HELD-SOURCE, `:make_only(#binary_file,File,Path)`).
        INFERENCE from write_open/4's order (make_only, else remove the
        old file and make_only again): it makes a new, empty file and
        fails when the name is taken.  OURS: version 1, size 0, the
        contents an empty 16-bit string, entered in the parent
        directory."""
        path = K.deref(m.x[1])
        if not isinstance(path, K.Str):
            raise K.Refusal('unbound argument' if isinstance(path, K.Var) else 'simpos',
                            'binary_file make_only/3 of %r' % (path,))
        d, base = split(m, path.text, 'binary_file make_only/3')
        if d is None or d.cid != 'simpos##directory' or entries_named(m, d, base):
            return m.fail()
        f = K.new_instance(m.lib, 'simpos##binary_file', m)
        for k, v in (('name', K.Str(base)), ('version', 1), ('size', 0),
                     ('full_name', K.Str('%s>%s.1' % (m.get_slot(d, 'full_name').text, base))),
                     ('contents', K.Str('')), ('directory', d)):
            m.set_slot(f, k, v)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(base), f]), m.get_slot(d, 'entries')))
        return m.proceed() if m.unify(m.x[0], f) else m.fail()

    def binary_file(m, i, what):
        f = K.deref(m.x[i])
        if not isinstance(f, K.Instance) or f.cid != 'simpos##binary_file':
            raise K.Refusal('simpos', 'binary_file %s: receiver %r' % (what, f))
        return f

    def file_close(m):
        """:close(File).  HELD call site: pimos_file close/2 @232 (the
        after-demon of close/3, PIMOS's 60, for a binary_file); kappa2
        SRVCNF.ESP:409, :424 (HELD-SOURCE).  OURS: the file no longer
        open."""
        f = binary_file(m, 0, 'close/1')
        m.set_slot(f, 'opened', 0)
        return m.proceed()

    # -- recreation plan S9 / C4 (2026-12-10): the on-disk side under the
    # TR-524 App. A classes.  binary_file's accessor/2, open/3,
    # request_data_size/2, write_data/2 and write_next/1 were models here
    # until then; they are now the printed (and CESP-port) ESP methods of
    # standin/binary_file.esp, logical_file.esp, binary_file_accessor.esp
    # and buffer.esp, and only the physical file below them is modelled.

    def physical(m, i, what):
        p = K.deref(m.x[i])
        if not isinstance(p, K.Instance) or p.cid != 'simpos##physical_binary_file':
            raise K.Refusal('simpos', 'physical_binary_file %s: receiver %r' % (what, p))
        f = K.deref(m.get_slot(p, 'logical'))
        if not isinstance(f, K.Instance) or f.cid != 'simpos##binary_file':
            raise K.Refusal('simpos', 'physical_binary_file %s: no logical file (%r)' % (what, f))
        return f

    def held_codes(m, f, what):
        c = K.deref(m.get_slot(f, 'contents'))
        if not isinstance(c, K.Str):
            raise K.Refusal('simpos', 'physical_binary_file %s: the model holds no contents of %r'
                            % (what, K.deref(m.get_slot(f, 'full_name'))))
        return c.codes()

    def marker_of(m, i, what):
        mk = K.deref(m.x[i])
        if not isinstance(mk, K.Instance) or mk.cid != 'simpos##binary_file_marker':
            raise K.Refusal('unbound argument' if isinstance(mk, K.Var) else 'simpos',
                            'physical_binary_file %s: marker %r' % (what, mk))
        return mk

    def buffer_of(m, i, what):
        b = K.deref(m.x[i])
        if not isinstance(b, K.Instance) or b.cid != 'simpos##buffer':
            raise K.Refusal('unbound argument' if isinstance(b, K.Var) else 'simpos',
                            'physical_binary_file %s: buffer %r' % (what, b))
        return b

    def buffer_codes(m, b, what):
        """the elements of the buffer's data that count: data_size bytes
        of element_size-bit elements (buffer.esp)"""
        s = K.deref(m.get_slot(b, 'data'))
        if not isinstance(s, K.Str):
            raise K.Refusal('simpos', 'physical_binary_file %s: no data in the buffer (%r)' % (what, s))
        n = m.get_slot(b, 'data_size') * 8 // m.get_slot(b, 'element_size')
        return s.codes()[:n]

    def must_be_open(m, f, what):
        if K.deref(m.get_slot(f, 'opened')) == 0:
            raise K.Refusal('simpos', 'physical_binary_file %s: the file is not open' % what)

    def store(m, f, codes):
        new = K.Str('')
        new.set_codes(codes)
        m.set_slot(f, 'contents', new)
        m.set_slot(f, 'size', 2 * len(codes))

    def physical_open(m):
        """:open(Pfile, OpenMode, Lfile, Status).  Called PRINTED by
        local_logical_file do_open/2 (TR-524 PDF p37).  OURS: the logical
        file's `opened` is the open mode; the status and TR-524's
        concurrency rule (p13-14) are not consulted."""
        f = physical(m, 3, 'open/4')
        mode = K.deref(m.x[0])
        if not isinstance(mode, K.Atom):
            raise K.Refusal('simpos', 'physical_binary_file open/4 with the mode %r' % (mode,))
        m.set_slot(f, 'opened', mode)
        return m.proceed()

    def physical_add(m):
        """:add(Pfile, Buffer, Marker, AccessStatus).  Called PRINTED by
        local_binary_file do_add/3 (TR-524 PDF p37).  OURS: the buffer's
        data appended to the contents (16-bit codes, as psi/simpos_fs.py's
        text files; size two bytes a code), and the marker set to where it
        landed (as the CESP port's add/3, bfiles.esp)."""
        f = physical(m, 3, 'add/4')
        must_be_open(m, f, 'add/4')
        b, mk = buffer_of(m, 0, 'add/4'), marker_of(m, 1, 'add/4')
        old = held_codes(m, f, 'add/4')
        m.set_slot(mk, 'pos', 2 * len(old))
        store(m, f, old + buffer_codes(m, b, 'add/4'))
        return m.proceed()

    def physical_write(m):
        """:write(Pfile, Buffer, Marker, AccessStatus).  Called by
        local_binary_file do_write/3 (INFERENCE, as do_add).  OURS: the
        buffer's data written over the contents at the marker's position
        (bytes, two a code), the file growing past its end (padded with 0
        codes, as the CESP port's write/6 pads, bfiles.esp)."""
        f = physical(m, 3, 'write/4')
        must_be_open(m, f, 'write/4')
        b, mk = buffer_of(m, 0, 'write/4'), marker_of(m, 1, 'write/4')
        old, data = held_codes(m, f, 'write/4'), buffer_codes(m, b, 'write/4')
        at = m.get_slot(mk, 'pos') // 2
        old = old + [0] * max(0, at - len(old))
        store(m, f, old[:at] + data + old[at + len(data):])
        return m.proceed()

    def physical_read(m):
        """:read(Pfile, Buffer, Marker, AccessStatus).  Called PRINTED by
        local_binary_file do_read/3 (TR-524 PDF p37).  OURS: up to the
        buffer's capacity (byte_size) of the contents from the marker's
        position put in the buffer as a new 16-bit string, data_size what
        was read (the CESP port's read/3 then request_data_size/2)."""
        f = physical(m, 3, 'read/4')
        must_be_open(m, f, 'read/4')
        b, mk = buffer_of(m, 0, 'read/4'), marker_of(m, 1, 'read/4')
        codes = held_codes(m, f, 'read/4')
        at = m.get_slot(mk, 'pos') // 2
        got = codes[at:at + m.get_slot(b, 'byte_size') // 2]
        s = K.Str('')
        s.set_codes(got)
        m.set_slot(b, 'data', s)
        m.set_slot(b, 'element_size', 16)
        m.set_slot(b, 'data_size', 2 * len(got))
        return m.proceed()

    remote_or_local_kl0 = models.get(('simpos##pathname', 'class', 'remote_or_local', 6))

    def remote_or_local(m):
        """:remote_or_local(#pathname, Pathname, Node, Local, FullPathname,
        _).  psi/kl0.py's model (pathname_remote_or_local) binds the local
        part (the fourth argument, held callers cil ds_fep.esp:909 and
        pimfep##simpos_user_device @d6) and leaves the fifth unbound.
        TR-524 PDF p37 (App. A, logical_file open/5, PRINTED) reads the
        fifth as FullPathname and passes it to the open.  INFERENCE: for a
        local pathname the full pathname is the pathname itself (TR-524
        p9: a local pathname starts at the local root '>').  This wraps
        kl0's model (kl0.py is not edited here): the fifth argument is
        bound first, then kl0's model runs; a remote pathname still
        refuses there.  FINDING for kl0.py's owner: fold this in."""
        path = K.deref(m.x[0])
        if isinstance(path, K.Str) and '::' not in path.text and not m.unify(m.x[3], path):
            return m.fail()
        # the sixth, the kind of node (celplace, IFS No.57, 2026-12-27; HELD
        # USAGE vpnr parser.esp:134-145, :169-176: the callers' clauses take
        # the atom remote_node, else local): `local_node`, INFERENCE by its
        # pair; unbound, it unified with remote_node
        if isinstance(path, K.Str) and '::' not in path.text and not m.unify(m.x[4], K.Atom('local_node')):
            return m.fail()
        return remote_or_local_kl0(m)

    def input_stream(m, i, what):
        s = K.deref(m.x[i])
        if not isinstance(s, K.Instance) or s.cid != 'simpos##standard_input_file':
            raise K.Refusal('simpos', 'standard_input_file %s: receiver %r' % (what, s))
        f = m.get_slot(s, 'file')
        text = m.get_slot(f, 'contents') if isinstance(f, K.Instance) else None
        if not isinstance(text, K.Str):
            raise K.Refusal('simpos', 'standard_input_file %s: %r holds no contents here' % (what, f))
        return s, text.codes()

    def input_getb(m):
        """:getb(In, Buffer, N).  HELD call site: pimos_file local getb/4
        @259-25f (PIMOS's 210: Buffer a new 16-bit string of the message's
        Size, then the reply {Id, 1, substring(Buffer, 0, N)}; after
        end_of_input/1, which answers {Id, 2, ""}).  OURS: up to Size
        codes from the stream's character position (`chars`) put in
        Buffer, N how many."""
        s, codes = input_stream(m, 2, 'getb/3')
        buf = K.deref(m.x[0])
        if not isinstance(buf, K.Str):
            raise K.Refusal('simpos', 'standard_input_file getb/3 into %r' % (buf,))
        at = m.get_slot(s, 'chars')
        room = buf.codes()
        got = codes[at:at + len(room)]
        buf.set_codes(got + room[len(got):])
        m.set_slot(s, 'chars', at + len(got))
        return m.proceed() if m.unify(m.x[1], len(got)) else m.fail()

    def input_getl(m):
        """:getl(In, Line).  HELD-SOURCE call site: MENDELS mdl_check.esp
        :97-100 (`:end_of_input(File)` tested first, then `:getl(File,
        LineS)` on TEMP>compiler.msg, opened by med_utility open_file/5).
        INFERENCE: the next line without its newline (0x000a); OURS: fails
        at the end.  HELD USAGE that each line, an empty one too, is given
        once (gap G2, 2026-12-27): the loops that rebuild a file line by
        line, kwic-esp src/functions.esp:132-137 copy/3 (getl, putl; run
        on DISC's texts in test_disc.py), disc util.esp:316-329
        file_to_window/2 and chal file.esp:155-164 (getl, insert_string,
        a line feed)."""
        s, codes = input_stream(m, 1, 'getl/2')
        at = m.get_slot(s, 'chars')
        if at >= len(codes):
            return m.fail()
        end = codes.index(0x0a, at) if 0x0a in codes[at:] else len(codes)
        line = K.Str('')
        line.set_codes(codes[at:end])
        m.set_slot(s, 'chars', min(end + 1, len(codes)))
        return m.proceed() if m.unify(m.x[0], line) else m.fail()

    term_end = models[('simpos##standard_input_file', 'instance', 'end_of_input', 1)]

    def input_end(m):
        """:end_of_input(In), in two readings (OURS): a stream from which a
        term has been read (gett/2, `position` > 0) is at its end when
        every term has been read (kl0 Machine.input_end, unchanged); any
        other is at its end when every character has been read (`chars`,
        getb/3 and getl/2).  So a fresh stream is at its end only when
        its file is empty.  HELD call sites of the character reading:
        pimos_file local getb/4 @240 and end_of_file/4 @207 (PIMOS's 210
        and 220 on any file, an object file too), MENDELS mdl_check.esp:97
        (before getl/2)."""
        s = K.deref(m.x[0])
        if isinstance(s, K.Instance) and s.cid == 'simpos##standard_input_file' \
                and m.get_slot(s, 'position') > 0:
            return term_end(m)
        s, codes = input_stream(m, 0, 'end_of_input/1')
        return m.proceed() if m.get_slot(s, 'chars') >= len(codes) else m.fail()

    def file_user(m):
        """:owner_name(File, Name) and :update_user_name(File, Name).  HELD
        call sites: pimos_file get_describe_info/2 @3ab, @3af (PIMOS's
        222, the first two fields of the reply).  OURS: the PSI's one user,
        psi/simpos_fs.py USER (pmpsi), for every file: no held file
        records its owner."""
        import simpos_fs
        binary_file(m, 1, 'owner_name/2')
        return m.proceed() if m.unify(m.x[0], K.Str(simpos_fs.USER)) else m.fail()

    def file_date(m):
        """:creation_date(File, Date) and :modification_date(File, Date).
        HELD call sites: pimos_file get_describe_info/2 @3b3, @3bc, each
        then `:get_string(Date, DateString, TimeString)`.  OURS: a
        simpos##date_time made by its now/2 (psi/standin/date_time.esp:
        the class slots, 33742 and 0, the PSI's clock that does not run),
        the same for every file."""
        binary_file(m, 1, 'creation_date/2')
        C = K.ClassRef('simpos##date_time')
        d = K.new_instance(m.lib, 'simpos##date_time', m)
        m.set_slot(d, 'date', m.get_slot(C, 'date'))
        m.set_slot(d, 'time', m.get_slot(C, 'time'))
        return m.proceed() if m.unify(m.x[0], d) else m.fail()

    MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()

    def date_get_string(m):
        """:get_string(DateTime, DateString, TimeString).  HELD call sites:
        pimos_file get_describe_info/2 @3b8, @3c1 (the third to sixth
        fields of 222's reply).  The form is PIMOS's reader's, not SIMPOS's
        (INFERENCE): DD-Mon-YY and HH:MM:SS, what PIMOS's
        normalize_date_time takes apart (library/utility/fileutil.kl1:
        31-58, ref/pimm/fep.py attribute_string).  The date is the days
        from 01-Jan-1901 and the time the milliseconds from midnight
        (psi/standin/date_time.esp's head comment)."""
        import datetime
        d = K.deref(m.x[2])
        if not isinstance(d, K.Instance) or d.cid != 'simpos##date_time':
            raise K.Refusal('simpos', 'date_time get_string/3: receiver %r' % (d,))
        day = datetime.date(1901, 1, 1) + datetime.timedelta(m.get_slot(d, 'date'))
        ms = m.get_slot(d, 'time')
        ds = '%02d-%s-%02d' % (day.day, MONTHS[day.month - 1], day.year % 100)
        ts = '%02d:%02d:%02d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60)
        return m.proceed() if m.unify(m.x[0], K.Str(ds)) and m.unify(m.x[1], K.Str(ts)) else m.fail()

    def time_get_string(m):
        """:get_string(Time, String).  KNOV (IFS No.21, 2026-12-09): kvs.esp
        :145-147 `:now(#time,Time), :get_string(Time,T2)`, shown as `[ 時刻
        T2 ]` at the end of a verification; manual.j Fig. 4-11 prints the
        time as ＨＨ：ＭＭ：ＳＳ (classes.tsv row time get_string/2).  The
        form HH:MM:SS as date_time get_string/3's time; the count is
        milliseconds (standin/time.esp)"""
        t = K.deref(m.x[1])
        if not isinstance(t, K.Instance) or t.cid != 'simpos##time':
            raise K.Refusal('simpos', 'time get_string/2: receiver %r' % (t,))
        ms = m.get_slot(t, 'count')
        ts = '%02d:%02d:%02d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60)
        return m.proceed() if m.unify(m.x[0], K.Str(ts)) else m.fail()

    def link_counter(m):
        """:link_counter(File, N).  HELD call site: pimos_file
        get_describe_info/2 @3c5 (222's seventh field).  OURS: 1, as
        ref/pimm/fep.py's home files answer."""
        binary_file(m, 1, 'link_counter/2')
        return m.proceed() if m.unify(m.x[0], 1) else m.fail()

    def new_version(m, text, who):
        """A NEW binary_file for the pathname TEXT, the next version of its
        name in its parent directory, empty (output_create's file, TR-524
        PDF p9); None when the parent is not there.  OURS bookkeeping:
        the file is listed in m.output_files for the drives' report
        (test_mendels_drive.py written()); the machine does not read it."""
        if '>' in text:
            i = text.rindex('>')
            parent, base = text[:i] or '>', text[i + 1:]
        elif ':' in text:
            i = text.rindex(':')
            parent, base = text[:i + 1], text[i + 1:]
        else:
            parent, base = '', text
        parts = base.split('.')
        if len(parts) >= 3 and parts[-1].isdigit():
            raise K.Refusal('simpos', '%s of %r: a version in the pathname (not stood in)' % (who, text))
        d = m.fs_lookup(root(m), parent, 0)
        if not base or not isinstance(d, K.Instance) or d.cid != 'simpos##directory':
            return None
        v = max([m.get_slot(x, 'version') for x in entries_named(m, d, base)
                 if x.cid == 'simpos##binary_file'] + [0]) + 1
        f = K.new_instance(m.lib, 'simpos##binary_file', m)
        for k, val in (('name', K.Str(base)), ('version', v), ('size', 0),
                       ('full_name', K.Str('%s>%s.%d' % (m.get_slot(d, 'full_name').text, base, v))),
                       ('contents', K.Str('')), ('directory', d)):
            m.set_slot(f, k, val)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(base), f]), m.get_slot(d, 'entries')))
        if not hasattr(m, 'output_files'):
            m.output_files = []
        m.output_files.append(f)
        return f

    def output_create(m):
        """:create(#standard_output_file, Out, Path) -- the MENDELS drives
        (2026-11-30).  HELD-SOURCE callers: MENDELS interf.esp:38-40 (after
        :delete_path_name(#path, File), File the TEMP directory's pathname
        and "interface.kl1"), med_util.esp:117-122, tsl_input.esp:1144-1150
        (a failure falls to the next clause, the bare name, then to a
        failure or :error(#system_io, file, 2, ..)), cpro_sys.esp:159.
        INFERENCE: Path a pathname string, as standard_input_file's (an
        absolute pathname, or a logical name `me:x`, or a bare name in the
        default directory: kl0 fs_lookup's three forms); the file a NEW
        binary_file in the parent directory, the next version of its name
        (TR-524 PDF p9, folio 8: "The version ... is assigned by the file
        system and incremented every time a file is newly created", as
        kl0 file_new_version; confirmed by the owner, 2026-11-30); a parent that is not there FAILS.  OURS:
        the file entered at create, empty until close_output/1 (window.md
        :607, :1663 USAGE "close (and write out)"); a pathname that gives
        a version, or anything but a string, refuses loudly."""
        path = K.deref(m.x[1])
        if not isinstance(path, K.Str):
            raise K.Refusal('unbound argument' if isinstance(path, K.Var) else 'simpos',
                            'standard_output_file create/3 of %r (only a pathname string is stood in)' % (path,))
        f = new_version(m, path.text, 'standard_output_file create/3')
        if f is None:
            return m.fail()
        out = K.new_instance(m.lib, 'simpos##standard_output_file', m)
        m.set_slot(out, 'file', f)
        m.set_slot(out, 'text', K.Str(''))
        m.set_slot(out, 'closed', 0)
        return m.proceed() if m.unify(m.x[0], out) else m.fail()

    def output_stream(m, i, what):
        s = K.deref(m.x[i])
        if not isinstance(s, K.Instance) or s.cid != 'simpos##standard_output_file':
            raise K.Refusal('simpos', 'standard_output_file %s: receiver %r' % (what, s))
        if m.get_slot(s, 'closed'):
            raise K.Refusal('simpos', 'standard_output_file %s after close_output/1' % what)
        return s

    def output_add(m, s, codes):
        new = K.Str('')
        new.set_codes(K.deref(m.get_slot(s, 'text')).codes() + codes)
        m.set_slot(s, 'text', new)

    def output_line(m, s, codes):
        """putl's line: a newline (0x000a) and then the line's codes, the
        newline left out while the file is still empty.  KNOWN-PLAINTEXT
        (2026-11-30, MENDELS's next gaps): the held mendels/example1-3.mdl,
        which object_mdl.esp write_mdl/3 wrote through cpro_sys.esp's nl/1
        (`:putl(Obj, "")`), write_string/2 (`:putl(Obj, X)`) and
        put_string/3 (putb/3): `...;` nl, write_string("dec"), nl,
        put_string("        fmethods(") is held as `;\n\ndec\n
        fmethods(`, the method lines `):-` wt_string ... as `):-\n
        true |\n                true;`, and each file ends `\nend.`
        with no newline after it: the newline comes BEFORE the line.  The
        files begin `object` although write_mdl/3's first write is `:nl`:
        no newline on an empty file (INFERENCE, the one fitted rule).
        Before 2026-11-30 this was the string then a newline (INFERENCE);
        standard_io_buffer putl/2 follows this layout too since MENDELS's
        recommended gaps (2026-11-30, mendels_simpos.py)."""
        text = K.deref(m.get_slot(s, 'text'))
        output_add(m, s, ([0x0a] if text.codes() else []) + codes)

    def output_putl2(m):
        """:putl(Out, String).  HELD-SOURCE: MENDELS interf.esp (45 sends,
        e.g. :47-52 the module header), cpro_sys.esp:209; window.md :851
        (98 uses).  The line: output_line (KNOWN-PLAINTEXT, the held .mdl
        files); OURS: anything but a string refuses."""
        s = output_stream(m, 1, 'putl/2')
        t = K.deref(m.x[0])
        if not isinstance(t, K.Str):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'standard_output_file putl/2 of %r' % (t,))
        output_line(m, s, t.codes())
        return m.proceed()

    def output_putl1(m):
        """:putl(Out).  HELD-SOURCE: MENDELS interf.esp:53-55 (three after
        the header), cal-esp control.esp:346 (to a window).  INFERENCE: an
        empty line, as putl(Out, "") (output_line)."""
        s = output_stream(m, 0, 'putl/1')
        output_line(m, s, [])
        return m.proceed()

    def output_putt(m):
        """:putt(Out, Term).  HELD-SOURCE: MENDELS med_util.esp:170-171
        write_file/2 (from save_file/7, med_remake.esp:416-417, the term
        then the atom `.`), cpro_sys.esp writeq/2; cal-esp control.esp:358.
        The text: unparse() (KNOWN-PLAINTEXT, the held example*.med)."""
        s = output_stream(m, 1, 'putt/2')
        v = K.Str('')
        # DISC (2026-12-09): after unquote_atom/1 atoms are written bare
        # (standin/standard_output_file.esp, INFERENCE there)
        q = K.deref(m.get_slot(s, 'quote_atom'))
        # cbcdss (2026-12-27): with the pool set_unparsing_operator/2 gave
        # (standin/standard_output_file.esp), as the buffer's putt/2 (PAPYRUS)
        import mendels_simpos
        v.text = unparse(K, m.x[0], quote=not (isinstance(q, K.Atom) and q.name == 'off'),
                         ops=mendels_simpos.unparsing_ops(K, m, s))
        output_add(m, s, v.codes())
        return m.proceed()

    def output_putt4(m):
        """:putt(Out, Term, VarsIn, VarsOut).  HELD-SOURCE: MENDELS
        cpro_sys.esp:31 writeq/4, from key_tree.esp save_tree2/4 (:884-893,
        the table from symbolizer get_variable/5) and field_tree.esp; the
        form window.md §2.4 (gett/4's table).  The text: unparse() with
        the table's variables written as their names (KNOWN-PLAINTEXT, the
        held mendels/tree.key `[(root,N0),[]]`).  OURS: the table's entries
        {Name, Var} (standin/symbolizer.esp get_variable/5).  A variable
        the table does not name gets a name (putt4_names: `A` first,
        KNOWN-PLAINTEXT the held example*.kl1) and VarsOut adds it."""
        s = output_stream(m, 3, 'putt/4')
        names, t = [], K.deref(m.x[1])
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not (isinstance(e, K.Vec) and len(e.args) == 2 and isinstance(K.deref(e.args[0]), K.Str)):
                raise K.Refusal('simpos', 'standard_output_file putt/4: table entry %r' % (e,))
            v = K.deref(e.args[1])
            if isinstance(v, K.Var):
                names.append((v, K.deref(e.args[0]).text))
            t = K.deref(t.args[1])
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'standard_output_file putt/4: table %r' % (t,))
        given = putt4_names(m.x[0], names)
        v = K.Str('')
        v.text = unparse(K, m.x[0], names=names + given)
        output_add(m, s, v.codes())
        out = m.x[1]
        for var, name in reversed(given):
            out = K.Cons(K.Vec([K.Str(name), var]), out)
        return m.proceed() if m.unify(m.x[2], out) else m.fail()

    def output_putt3(m):
        """:putt(Out, Term, Table).  HELD-SOURCE callers: desq
        compp4t.esp:222, :229 `:putt(Fo,Comp_buff,Nvi)`, Nvi bound nowhere
        and not read again; cal2.12 translate.esp:403, chal
        translate.esp:250 with a table gett/3 gave.  INFERENCE: putt/4
        without VarsOut (as standard_io_buffer's putt/3,
        mendels_simpos.py); an unbound Table is an empty one and gets the
        table of the names given (DESQ, IFS No.64, 2026-12-27)"""
        table = K.deref(m.x[1])
        out = m.x[2]
        if isinstance(table, K.Var):
            m.x[1], m.x[2], m.x[3] = K.NIL, table, out
        else:
            m.x[2], m.x[3] = K.Var(), out
        return output_putt4(m)

    def putt4_names(term, names):
        """[(Var, name)] for the variables of TERM the table does not name,
        in the order putt writes them: `A`, `B`, ... `Z`, then `A1` ...,
        skipping a name the table has.  KNOWN-PLAINTEXT for the first: the
        held mendels/example1-3.kl1, which obj_code.esp write_object_code/1
        wrote with writeq/4 (cpro_sys.esp:31, putt/4) and the table gett/4
        read from the .mdl (none: the .mdl has no variables), show
        ck_method/2's fresh Ans as `A` (`check_method(t1,[1],A):-`,
        `true | A = yes.`; obj_code.esp:193-213).  INFERENCE: the names
        after `A` (the Prolog convention), and that VarsOut is VarsIn with
        the new entries at its head (each {Name, Var}, as get_variable/5's;
        obj_code.esp drops VarsOut, so the held files show neither).
        (MENDELS's register-yes drive, 2026-12-01; before, such a variable
        was written `_`.)"""
        return putt_names(K, term, names)

    def output_putb(m):
        """:putb(Out, String, Len).  HELD-SOURCE: MENDELS cpro_sys.esp:33
        put_string/3 (object_mdl.esp write_mdl/3, e.g. `"object  ",8`),
        cal-esp control.esp:359; window.md :447 (79 uses, USAGE
        cal-esp deb2.12/pmod.esp:68): the first Len characters of the
        string, no newline (INFERENCE from the usage: every MENDELS call
        gives the string's own length).  OURS: Len beyond the string, a
        negative Len, or a non-string refuses loudly.  MENDELS's next gaps
        (2026-11-30): seed 75's write_mdl/1."""
        s = output_stream(m, 2, 'putb/3')
        t, n = K.deref(m.x[0]), K.deref(m.x[1])
        if not isinstance(t, K.Str) or not isinstance(n, int) or isinstance(n, bool):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) or isinstance(n, K.Var) else 'simpos',
                            'standard_output_file putb/3 of %r, %r' % (t, n))
        codes = t.codes()
        if not 0 <= n <= len(codes):
            raise K.Refusal('simpos', 'standard_output_file putb/3: length %d of a %d-character string'
                            % (n, len(codes)))
        output_add(m, s, codes[:n])
        return m.proceed()

    def output_putc(m):
        """:putc(Out, Code).  HELD-SOURCE: MENDELS cpro_sys.esp:32 put/2 and
        :242 list_process/1 (write/2 of an atom, its name's codes one by
        one); window.md :448, PRINTED Giho 8609 p20 (one character).
        OURS: anything but an integer code 0..0xffff refuses loudly."""
        s = output_stream(m, 1, 'putc/2')
        c = K.deref(m.x[0])
        if not isinstance(c, int) or isinstance(c, bool) or not 0 <= c <= 0xffff:
            raise K.Refusal('unbound argument' if isinstance(c, K.Var) else 'simpos',
                            'standard_output_file putc/2 of %r' % (c,))
        output_add(m, s, [c])
        return m.proceed()

    def output_close(m):
        """:close_output(Out).  HELD-SOURCE: MENDELS interf.esp:20, :26,
        med_util.esp:136, cpro_sys.esp told/1; cal-esp control.esp:360.
        INFERENCE (window.md :1663, USAGE "close (and write out)";
        confirmed by the owner, 2026-11-30): the text written becomes the
        file's contents (16-bit codes, as
        psi/simpos_fs.py's text files, size two bytes a code); OURS: a
        second close, or a put after it, refuses loudly."""
        s = output_stream(m, 0, 'close_output/1')
        f = m.get_slot(s, 'file')
        text = K.deref(m.get_slot(s, 'text'))
        c = K.Str('')
        c.set_codes(text.codes())
        m.set_slot(f, 'contents', c)
        m.set_slot(f, 'size', 2 * len(c.codes()))
        m.set_slot(s, 'closed', 1)
        return m.proceed()

    def utility_copy(m):
        """:copy(#file_utility, From, To) -- MENDELS's register-yes drive
        (2026-12-01).  HELD-SOURCE callers: MENDELS register.esp
        mv_file_to_TEMP/3 (:mv_file_to_TEMP, before regist_1's write_mdl:
        `:create(#standard_input_file, File, FileName)` and close_input/1
        first, so the source is known to exist, then
        `:delete_path_name(#path, CopyFileName)` and
        `:copy(#file_utility, FileName, CopyFileName)`: the PARTS file kept
        as TEMP>$current.*) and mv_file_to_PARTS/3 (the way back); cal-esp
        cal2.12/file.esp:290-304 (two full pathname strings; its comment
        "New_fileとFileが等しくなければFileの中身をNew_fileにコピーする":
        File's contents copied to New_file).  INFERENCE: From the file
        From names (as retrieve/4 finds it, the newest version), To a NEW
        file, the next version of its name (as standard_output_file
        create/3, TR-524 PDF p9), holding From's contents; a source that
        is not there, or a To whose directory is not there, FAILS (as
        create/3; MENDELS probes the source first, so it never sees
        that).  OURS: only the two-string form is stood in; the list form
        euod DB/db1.esp:1030, cil ms_ist.esp:1849 and gog-esp
        CGS_INSTALLER.esp:211 send (`[From]`, `[To]`) refuses loudly."""
        src, dst = K.deref(m.x[0]), K.deref(m.x[1])
        if not (isinstance(src, K.Str) and isinstance(dst, K.Str)):
            raise K.Refusal('unbound argument' if isinstance(src, K.Var) or isinstance(dst, K.Var) else 'simpos',
                            'file_utility copy/3 of %r, %r (only two pathname strings are stood in)' % (src, dst))
        node = m.fs_lookup(root(m), src.text, 0)
        if node is None or node.cid != 'simpos##binary_file':
            return m.fail()
        f = new_version(m, dst.text, 'file_utility copy/3')
        if f is None:
            return m.fail()
        c = K.Str('')
        c.set_codes(K.deref(m.get_slot(node, 'contents')).codes())
        m.set_slot(f, 'contents', c)
        m.set_slot(f, 'size', m.get_slot(node, 'size'))
        return m.proceed()

    table = [
        (('simpos##standard_output_file', 'class', 'create', 3), output_create),
        (('simpos##standard_output_file', 'instance', 'putl', 2), output_putl2),
        (('simpos##standard_output_file', 'instance', 'putl', 1), output_putl1),
        (('simpos##standard_output_file', 'instance', 'putt', 2), output_putt),
        (('simpos##standard_output_file', 'instance', 'putt', 4), output_putt4),
        (('simpos##standard_output_file', 'instance', 'putt', 3), output_putt3),
        (('simpos##standard_output_file', 'instance', 'putb', 3), output_putb),
        (('simpos##standard_output_file', 'instance', 'putc', 2), output_putc),
        (('simpos##standard_output_file', 'instance', 'close_output', 1), output_close),
        (('simpos##binary_file', 'instance', 'owner_name', 2), file_user),
        (('simpos##binary_file', 'instance', 'update_user_name', 2), file_user),
        (('simpos##binary_file', 'instance', 'creation_date', 2), file_date),
        (('simpos##binary_file', 'instance', 'modification_date', 2), file_date),
        (('simpos##date_time', 'instance', 'get_string', 3), date_get_string),
        (('simpos##time', 'instance', 'get_string', 2), time_get_string),
        (('simpos##binary_file', 'instance', 'link_counter', 2), link_counter),
        (('simpos##standard_input_file', 'instance', 'getb', 3), input_getb),
        (('simpos##standard_input_file', 'instance', 'getl', 2), input_getl),
        (('simpos##standard_input_file', 'instance', 'end_of_input', 1), input_end),
        (('simpos##directory', 'instance', 'find_with_wildcard', 3), find_with_wildcard),
        (('simpos##directory', 'instance', 'delete_with_wildcard', 3), delete_with_wildcard),
        (('simpos##directory', 'instance', 'expunge', 1), expunge),
        (('simpos##directory', 'instance', 'remove', 3), remove),
        (('simpos##directory', 'instance', 'purge', 1), purge),
        (('simpos##directory', 'instance', 'purge', 2), purge2),
        (('simpos##directory', 'class', 'delete', 4), class_delete),
        (('simpos##directory', 'class', 'delete', 3), class_delete3),
        (('simpos##directory', 'class', 'rename', 5), class_rename),
        (('simpos##directory', 'class', 'parent_directory', 5), parent_directory),
        (('simpos##binary_file', 'class', 'make_only', 3), make_only),
        (('simpos##physical_binary_file', 'instance', 'open', 4), physical_open),
        (('simpos##physical_binary_file', 'instance', 'add', 4), physical_add),
        (('simpos##physical_binary_file', 'instance', 'write', 4), physical_write),
        (('simpos##physical_binary_file', 'instance', 'read', 4), physical_read),
        (('simpos##pathname', 'class', 'remote_or_local', 6), remote_or_local),
        (('simpos##binary_file', 'instance', 'close', 1), file_close),
        (('simpos##file_utility', 'class', 'copy', 3), utility_copy),
    ]
    for key, f in table:
        f.__module__ = __name__
        models[key] = f
