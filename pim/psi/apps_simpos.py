"""SIMPOS methods the SIMPOS-only ESP applications need (docs/apps_plan.md
§4; CHAL, IFS No.15, psi/chal.py, 2026-12-08), as kl0 models (Python):
stand-ins, NOT SIMPOS, whose classes are lost.  Each has its grade in
LABELS and its sources in its docstring.  Installed by kl0.py beside
psi/librarian_simpos.py.

The text of a standard_io_buffer is psi/mendels_simpos.py's: a Python
string in the slot `text`, a newline the character '\\n' (that module's
putl/2), read from the slot `position`.
"""
import re

import esp_reader

LABELS = {
    ('simpos##library_utility', 'class', 'assert', 3):
        'INTERPOLATED (selector and arguments USAGE: utter tour##tt_basic_predicate assert/2, tour_pri.esp:54 '
        '`:assert(#library_utility,tt_belief_system,Clause)`; the census row library_utility:assert/3; the '
        'held copy of library_utility, cil ds_bep.esp, has no such method); body OURS: a copy of the fact '
        'put last in the clause store of the class\'s predicate (kl0.dynamic_store, which pmi fd runs); a rule '
        'refuses',
    ('simpos##library_utility', 'class', 'assertz', 3):
        'INTERPOLATED (as assert/3; selector and arguments USAGE: COGITO sum inp.v32 read_clause/1 '
        '`:assertz(#library_utility,cogito_v32##dynamic,M)`, the census row library_utility:assertz/3); '
        'body OURS: as assert/3, the copy put last (the z of Prolog\'s assertz, INFERENCE)',
    ('simpos##library_utility', 'class', 'asserta', 3):
        'INTERPOLATED (as assert/3, tour_pri.esp:58); body OURS: the copy put first',
    ('simpos##library_utility', 'class', 'retract', 3):
        'INTERPOLATED (as assert/3, tour_pri.esp:63 `:retract(#library_utility,tt_belief_system,Clause)`); '
        'body OURS: the first asserted fact that unifies with Clause taken out, Clause left unified with it; '
        'none: fails; one solution only (every held caller cuts after it, tour_bel.esp:612); the source '
        'clauses of the class are not retracted (OURS)',
    ('simpos##library_utility', 'instance', 'get_class_names', 4):
        'INTERPOLATED (selector and arguments USAGE: PAPYRUS papyrus##data_base_manipulator set_class_items/2, '
        'demo/DATA_BASE/manipulator.esp.1:752-763 `:get_class_names(Utility,Package,all,List)`, each element '
        'turned into a menu item\'s string by symbolizer get_atom_string/3 and read back as the class name, '
        ':124-130; library_utility get_classes/4 answers ids, mendels_simpos.py); body OURS: the names '
        '(without the package) of the classes of Package in kl0\'s library, in its order; kind `all` only',
    ('simpos##library_utility', 'instance', 'term_to_string', 3):
        'INTERPOLATED (selector and arguments USAGE: PAPYRUS papyrus##papyrus_default_set_up_window '
        'get_logic_string/2, demo/EDITOR/set_up_window.esp.1:80-86, 116-118 `:term_to_string(Lib,{User,Logic},'
        'String)` for the setup window\'s fields; the inverse of string_to_term/3 below, :163-169); body OURS: '
        'the text standard_output_file putt/2 writes (simpos_files.unparse), so {system,nj} is `system(nj)`, '
        'as PAPYRUS prints a logic elsewhere ("filter class(system(nj))", OBSERVED)',
    ('simpos##library_utility', 'instance', 'string_to_term', 3):
        'INTERPOLATED (selector and arguments USAGE: PAPYRUS set_up_window.esp.1:163-169, 202-204 '
        '`:string_to_term(Lib,String,Term)` on a field\'s text, then set_logic_name/2 etc.); body OURS: the one '
        'term of the text read by psi/esp_reader.py (mendels_simpos.read_one, the system operators), a `.` '
        'not needed; a text with no term, or one that does not read, fails (INFERENCE)',
    ('simpos##library_utility', 'class', 'retract_all', 4):
        'INTERPOLATED (as assert/3, tour_pri.esp:67 `:retract_all(#library_utility,tt_belief_system,Name,'
        'Arity)`); body OURS: every asserted fact of Name/Arity taken out (the source clauses kept, OURS); '
        'always succeeds',
    ('simpos##directory', 'class', 'retrieve_with_wildcard', 4):
        'INTERPOLATED (selector and argument places USAGE docs/simpos/required/requirements.tsv, 13 uses in 7 '
        'programs: utter tour##tt_situation make_items_list/1, tour_sit.esp:47 `:retrieve_with_wildcard('
        '#directory,Name_list,"sit:sit*.txt",_)` reading each element as {String,_}; icotext ki_window.esp:'
        '163 {File_name,_}; disc util.esp:158 the fourth argument named Pathname); body OURS: the files of '
        'the directory the pattern\'s path names (a world name or a path, as directory retrieve) whose names '
        'match its last part (* and ?), one element {Name, File} per name (the file object: INFERENCE), in '
        'name order (OURS: no source gives SIMPOS\'s order); Path the directory\'s full name (INFERENCE from '
        'disc\'s name); no directory: []',
    ('simpos##pmacs_window', 'class', 'term_of_line', 6):
        'OURS (term_of_line/5, psi/kl1graph_simpos.py, read with the window\'s operator pool when one '
        'was asked for, as a standard_io_buffer reads, owner decision 2026-12-01)',
    ('simpos##standard_io_buffer', 'instance', 'getb', 3):
        'INFERENCE (as standard_input_file getb/3; selector and arguments USAGE celplace annealing.esp)',
    ('simpos##standard_io_buffer', 'instance', 'putf', 2):
        'INFERENCE (as putf/3 with no arguments; selector USAGE celplace vpnr_parser.esp)',
    ('simpos##standard_io_buffer', 'instance', 'putf', 3):
        'INTERPOLATED (selector and the argument list USAGE docs/simpos/subsystems/window.md §2.4 putf/3, '
        'cil ds_bep.esp:1484; the directives the window.md table\'s, INFERENCE from kwic\'s '
        're-implementation fncSPutf.esp; the forms taken \\n \\Nn \\Nb \\d \\Nd \\s \\q \\c, any other '
        'refused: OURS)',
    ('simpos##standard_output_file', 'instance', 'putf', 2):
        'INTERPOLATED (selector and arguments USAGE docs/simpos/subsystems/window.md §2.4 putf/2 and the '
        'standard_output_file row (77 uses); txtstrct make_wmdat.esp :putf(O_fio,"<node_data>"); the text '
        'as standard_io_buffer putf/3 makes it, with no arguments; added to the file with no newline of '
        'its own: INFERENCE, as putb/3; body OURS)',
    ('simpos##standard_output_file', 'instance', 'putf', 3):
        'INTERPOLATED (as putf/2, the argument list as standard_io_buffer putf/3 takes it; body OURS)',
    ('simpos##standard_input_file', 'instance', 'getc', 2):
        'INTERPOLATED (selector and meaning USAGE window.md §2.4 getc/2 "read one character", the '
        'standard_input_file row; txtstrct initial_wm.esp:229-231 get_char1/5 reads a file a code at a '
        'time, newline 16#"0A" and space 16#"2121" (:265-268); the position getl/2\'s; fails at the end, '
        'as getl/2 (initial_wm.esp:226-227 then asks end_of_input/1): OURS body)',
    ('simpos##standard_io_buffer', 'instance', 'putc', 2):
        'INTERPOLATED (selector and meaning USAGE window.md §2.4 putc/2 "write one character", PRINTED '
        'Giho 8609 p20; code 10 (key#lf) the newline: INFERENCE; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'text_string', 2):
        'OURS (not a SIMPOS method: the whole text as one string, for the stand-in windows\' putt/2 and '
        'putf/3, standin/pmacs_window.esp)',
    ('simpos##library', 'class', 'make_class_object', 2):
        'INTERPOLATED (selector and order HELD, pimfep pimos_string_io_invoker local get_class_object/3 '
        '@5a-86: check_info(template_file), then make_class_object/2, then get_class_object/3, so it makes '
        'the class object of a class whose template is in the library: docs/simpos/source_check_2026-11-24.md; '
        'body OURS: succeeds for a class loaded here, refuses another)',
    ('simpos##standard_io_buffer', 'instance', 'end_of_input', 1):
        'INTERPOLATED (selector USAGE window.md §2.4 end_of_input/1, the held COPY of library_utility, '
        'cil ds_bep.esp catalogue_by_tap; as standard_input_file end_of_input/1 (kl0): succeeds when '
        'what is left after the read position holds no term, here only layout or comments: OURS)',
    ('simpos##character', 'class', 'is_control', 2):
        'INFERENCE (selector and arguments USAGE txtstrct lex.esp:105, :183, the rule compiler skips such a '
        'code after its own tests for key#lf, tab and space); body OURS: the control codes of JIS X 0201, '
        '0-31 and 127; fails on any other code',
    ('simpos##character', 'class', 'to_lowercase', 3):
        'INFERENCE (selector and arguments USAGE txtstrct lex.esp:195 `(:to_lowercase(#character,ARG,ARG1),!, '
        '.. ARG1 ; .. ARG)`; sum you_edit.v32:1649): a capital letter\'s small one, else it fails, as cil.py '
        'to_uppercase/3; body OURS: the JIS letters (0x2341-0x235a) and the ASCII ones',
    ('simpos##pmacs_window', 'class', 'term_text', 6):
        'INFERENCE (putt/4 on a window, KNOV 2026-12-09: inf.esp writes each hypothesis rule with '
        '`:putt(W,Clause,Cvi,_)`, the table gett/4 read with it; the text and the table as standard_output_file '
        'putt/4, simpos_files.output_putt4, whose labels apply; selector term_text/6 OURS)',
    ('simpos##pmacs_window', 'class', 'term_text', 4):
        'OURS (not a SIMPOS method: putt/2\'s text for a window, simpos_files.unparse with the window\'s '
        'operator pool over the system operators; that a window\'s putt/2 writes with its pool\'s operators '
        'KNOWN-PLAINTEXT, CHAL\'s README session `p(wed)*p(tue) = 1++p(tue)++p(wed) .`, `++` an operator only '
        'CHAL\'s add_op/1 puts in the window\'s pool)',
    ('simpos##directory', 'class', 'current_directory', 3):
        'INFERENCE (selector and order USAGE CHAL file.esp:43-45 get_current_dir/2 `:current_directory('
        '#directory, _, Dir)`, Dir appended with ">" and a file name, control.esp:941-945; the first '
        'argument UNKNOWN, not read; Dir the full name of the directory a name with no logical name is '
        'looked up in, the process world\'s default (kl0 world_aliases): OURS).  KNOV (2026-12-09): fman.esp:'
        '122-125 and aman.esp:91-93 `:current_directory(#directory,Cdir,_), :find(Cdir,File,_,_)` read the '
        'FIRST argument and send it find/4, a directory\'s method: so the first argument is the directory '
        'object, the second its full name (INFERENCE from the two programs together)',
    ('simpos##directory', 'class', 'change_directory', 3):
        'INFERENCE (selector and arguments USAGE KNOV fman.esp:31-34 change_dir/2 `:change_directory('
        '#directory,default,_), :change_directory(#directory,Path,_)`, then find/1 looks a bare file name up '
        'in `:current_directory(#directory,Cdir,_)`; census row directory 1 use; meaning from the name: the '
        'calling process\'s default directory becomes Path (a name looked up as directory retrieve/3 does, '
        'relative to the current default), `default` the login\'s again; the third argument UNKNOWN, given '
        'the previous default as the world held it: OURS; the default kept as a full name: OURS representation)',
    ('simpos##operator_pool', 'instance', 'operator', 4):
        'INFERENCE (selector and arguments USAGE PAPYRUS 2026-12-10, the held editor_main set_operator/1 '
        '`:operator(Op,(;),_,Precedence)` and pretty_printer `:operator(OpPool,F,FType,FPre)`, demo/EDITOR/'
        'editor_main.esp.1:142, pretty.esp.1:345-355: the operator\'s type and priority in the pool; the pool '
        'the system operators (esp_reader.op_table) less the names remove_operator/2 took out, under the ones '
        'added; a name both infix and prefix answers the infix first: OURS; fails for a name that is no operator)',
    ('simpos##operator_pool', 'instance', 'is_prefix', 2):
        'INFERENCE (USAGE PAPYRUS pretty.esp.1:391-393 `:is_prefix(OpPool,Operator)`: succeeds when the name '
        'is a prefix operator of the pool, operator/4\'s table: OURS)',
    ('simpos##operator_pool', 'instance', 'is_infix', 2):
        'INFERENCE (USAGE PAPYRUS pretty.esp.1:395-397 `:is_infix(OpPool,Operator)`: as is_prefix/2 for an '
        'infix operator: OURS)',
    ('simpos##directory', 'instance', 'find', 4):
        'INFERENCE (selector and arguments USAGE KNOV fman.esp:122-125 find/1 `:find(Cdir,File,_,_)` on the '
        'current directory, as a test that File is there (check_setup1/2: "...ファイルが存在しません" when it '
        'fails); TR-056 PDF p23 (folio 21) prints find(Directory,Object,Name), a different arity: the meaning '
        'of the other two arguments UNKNOWN, here the object found and its full name: OURS)',
}


def install(models, K):
    """Add the methods to kl0's SIMPOS_MODELS.  A send's arguments are in
    m.x[0..] after the receiver, the receiver last."""
    import kl1graph_simpos as KG

    def buf(m, i):
        b = K.deref(m.x[i])
        if not isinstance(b, K.Instance):
            raise K.Refusal('simpos', 'standard_io_buffer: receiver %r' % (b,))
        return b

    def text(m, b):
        t = K.deref(m.get_slot(b, 'text'))
        return t.text.replace('<000a>', '\n') if isinstance(t, K.Str) else ''   # a file's line end (celplace)

    def set_text(m, b, s):
        v = K.Str('')
        v.text = s
        m.set_slot(b, 'text', v)

    def term_of_line(m):
        """:term_of_line(#pmacs_window, W, Line, ^Term, Vi, ^Vo) -- OURS:
        term_of_line/5 (kl1graph_simpos) with the operators of W's pool
        when W was asked for one (get_parsing_operator/2, standin/
        pmacs_window.esp; kl0 Machine.input_pool), else term_of_line/5
        itself.  CHAL (control.esp do/2) asks its window for the pool,
        adds its operators (add_op/1: `:` xfx 900, `::=`, `<->` ...) and
        reads each goal typed with gett/4 (get_term/3)."""
        w = K.deref(m.x[0])
        pool = m.input_pool(w) if isinstance(w, K.Instance) else None
        line = K.deref(m.x[1])
        if not isinstance(line, K.Str):
            raise K.Refusal('unbound argument' if isinstance(line, K.Var) else 'simpos',
                            'pmacs_window term_of_line/6 of %r' % (line,))
        text_ = line.text.strip()
        try:
            toks = esp_reader.tokens_ops(text_)
            if toks and toks[-1][0] == 'end':
                toks = toks[:-1]
            ops = esp_reader.op_table(KG.CLAUSE_OPS if pool is None else pool)
            r = esp_reader.OpReader(K, toks, ops)
            t = r.term(1200)
            if r.i != len(r.t):
                raise ValueError('reader: trailing %r' % (r.t[r.i:],))
        except ValueError as e:
            if not hasattr(m, 'unread'):
                m.unread = []
            m.unread.append((text_, str(e)))
            return m.fail()
        vo = m.x[3]
        for name, var in reversed(list(r.vars.items())):
            vo = K.Cons(K.Vec([K.Str(name), var]), vo)
        return m.proceed() if (m.unify(m.x[2], t) and m.unify(m.x[4], vo)) else m.fail()

    # `\`, parameters, modifiers, the command letter (window.md's table).
    # The modifiers taken: `<` (left), and `~` (GOG, F6 eleventh milestone,
    # 2026-12-12: READTERM.ESP:53 write_mokusu/2 `:putf(W,"\3.3~d\s",[Im,
    # moji(moku)])`, the score display's point counts).  kwic's held
    # re-implementation fncSPutf.esp reads `~` as a modifier (modifier/1,
    # :51) and its put_number_complemental/3 (:204) leaves the number as
    # it is: INFERENCE (`~` has no effect here, as there); the name says
    # SIMPOS gave it a meaning ("complemental") that no held text shows.
    # Before, `\3.3~d` was not a directive: `\s` then took the integer.
    # `>` (the parallel GOG, 2026-12-27: DISPB3.ESP:97 `\.10>s:  \s`): a
    # modifier there too (:49), and only `<` changes the side (put_aside/7),
    # so it is the default, right-justified (INFERENCE)
    DIRECTIVE = re.compile(r'\\([0-9.@]*)([<~>]*)([A-Za-z])')
    PUTF_TILDE = True        # False: `~` not a modifier, as before (injection putf_tilde_not_a_modifier)

    def putf3(m):
        """:putf(Buf, Format, Args) -- Format's text with its directives
        replaced (LABELS): `\\n` (`\\Nn`) N newlines, `\\Nb` N blanks, `\\d`
        an integer (`\\Nd` right-justified in N columns, INFERENCE), `\\s`
        a string, `\\q` a term as putt/2 writes it, `\\c` a character code;
        Args a list taken in order.  CHAL: control.esp show_watch/2
        `:putf(W, "\\n\\2b\\dmsec\\n", [Millisecond])`, the README's
        `  1011msec` between empty lines (KNOWN-PLAINTEXT for \\n, \\2b and
        \\d)."""
        b = buf(m, 2)
        set_text(m, b, text(m, b) + formatted(m, 'standard_io_buffer', m.x[0], m.x[1], b))
        return m.proceed()

    def getb3(m):
        """:getb(Buf, String, ^N): what is not read yet put in STRING from its
        first element, N how many (celplace annealing.esp write_to_file/2,
        IFS No.57, 2026-12-27; as standard_input_file getb/3, simpos_files)"""
        b = buf(m, 2)
        pos = K.deref(m.get_slot(b, 'position'))
        s, t = K.deref(m.x[0]), text(m, b)
        if not isinstance(s, K.Str):
            raise K.Refusal('simpos', 'standard_io_buffer getb/3 into %r' % (s,))
        room = s.codes()
        got = list(esp_reader.text_codes(K, t[pos if isinstance(pos, int) else 0:]))[:len(room)]
        s.set_codes(got + list(room[len(got):]))
        m.set_slot(b, 'position', len(t))
        return m.proceed() if m.unify(m.x[1], len(got)) else m.fail()

    def putf2(m):
        """:putf(Buf, Format): no arguments (celplace, IFS No.57, 2026-12-27,
        vpnr_parser.esp cell_param/6 `:putf(Buff,Ltop)`, a string with no
        directive in it; as standard_output_file's putf/2)"""
        b = buf(m, 1)
        set_text(m, b, text(m, b) + formatted(m, 'standard_io_buffer', m.x[0], K.NIL, b))
        return m.proceed()

    def formatted(m, who, f, t, b=None):
        """putf's text: the format F with its directives replaced by the
        argument list T's elements (putf3's doc).  B, the buffer written to:
        `\\q` writes with its operator pool, as putt/2 does (2026-12-27;
        before, the pool was passed over)"""
        import simpos_files
        f = K.deref(f)
        if not isinstance(f, K.Str):
            raise K.Refusal('unbound argument' if isinstance(f, K.Var) else 'simpos',
                            '%s putf format %r' % (who, f))
        args, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            args.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'standard_io_buffer putf/3 arguments %r' % (t,))
        fmt, out, i, k = f.text, [], 0, 0

        def arg(d):
            nonlocal k
            if k >= len(args):
                raise K.Refusal('simpos', 'putf/3: %r has more directives than arguments' % fmt)
            k += 1
            return args[k - 1]
        while i < len(fmt):
            mt = DIRECTIVE.match(fmt, i)
            if fmt[i] != '\\' or not mt:
                out.append(fmt[i])
                i += 1
                continue
            ps, mods, d = mt.groups()
            if '~' in mods and not PUTF_TILDE:
                out.append(fmt[i])
                i += 1
                continue
            if '@' in ps:
                # `@` takes a parameter from the argument list (window.md
                # putf directives, INFERENCE from kwic's fncSPutf.esp); CIL
                # (2026-12-15): es_wks.esp indent/4 `:putf(W, "\\.@b" + FMT,
                # [Tab|List])`, the workspace's messages indented by Tab
                ps = ''.join(str(arg('@')) if ch == '@' else ch for ch in ps)
            if ps and not ps.strip('.'):
                # parameters all empty (`\.s`, CIL es_dic.esp input_variable
                # "\.s => ", the workspace's answer `A => ...`): as none
                # (INFERENCE: an empty parameter takes its default)
                ps = ''
            if d in 'bn' and '.' in ps:
                # `\N.Mb`: the count is the product of the parameters
                # (window.md, `\.@b`), an empty one 1 (INFERENCE); `\.2n`
                # the same (Kappa-II, 2026-12-26: DBIWD.ESP's heading)
                cnt = 1
                for q in ps.split('.'):
                    cnt *= int(q) if q else 1
                out.append((' ' if d == 'b' else '\n') * cnt)
                i = mt.end()
                continue
            left = '<' in mods
            n = int(ps) if ps.isdigit() else None
            if d == 'd' and re.fullmatch(r'\d+\.\d+', ps):
                # `\N.Md` (GOG READTERM.ESP:53 `\3.3~d`, DISPTAI.ESP:204 /
                # :210 `\3.3d`): the number's digits cut to M, blanks to N
                # before them (`<`: after), as fncSPutf.esp put_number/6
                # (:193-202) does: INFERENCE (window.md's table, kwic's
                # re-implementation)
                a = arg(d)
                if not isinstance(a, int) or isinstance(a, bool):
                    raise K.Refusal('simpos', 'putf/3: \\d of %r' % (a,))
                w, pr = (int(x) for x in ps.split('.'))
                # with `<`, the last M digits: the parallel GOG (2026-12-27)
                # DISPB3.ESP:413-417 writes a time's milliseconds by
                # `\3.3<d` of Msec+1000, which is their three digits (188 ->
                # 1188 -> `188`) only so.  INFERENCE from that use, for `<`
                # only (kwic's cut_list keeps the first ones)
                t = str(int(a))
                t = t[-pr:] if left and pr else t[:pr]
                out.append(t.ljust(w) if left else t.rjust(w))
                i = mt.end()
                continue
            if d == 's' and re.fullmatch(r'\d+\.\d+', ps) and k < len(args):
                # GOG (IFS No.52, 2026-12-10): `\W.Ps`, the string cut to P
                # characters and right-justified in W columns (`<` left).
                # The held DISPTAI.ESP display_shohi_jikan/2 `:putf(W,
                # " \s \8.8s\n \s \8.8s", [...])`, the players' clocks.
                # INFERENCE (from \Nd's justification above and the C
                # printf form the notation shares); before, refused
                a = arg(d)
                if not isinstance(a, K.Str):
                    raise K.Refusal('simpos', 'putf/3: \\s of %r' % (a,))
                w, pr = (int(x) for x in ps.split('.'))
                t = a.text[:pr]
                out.append(t.ljust(w) if left else t.rjust(w))
                i = mt.end()
                continue
            if re.fullmatch(r'\.\d+', ps) and d in 'cds':
                # COGITO (sum, IFS No.45, 2026-12-10): `\.Mc`, `\.Md`,
                # `\.Ms` with no first parameter, fwindow.v32 display/3
                # `:putf(W,"\.46c\n",[#"="])`, `"\.3d:"`, `"| 対象=\.20s ..."`.
                # As kwic's re-implementation fncSPutf.esp command/9 reads
                # N.M (kwic-esp-002, INFERENCE as window.md's table): the
                # first parameter N defaults to 1; c gives M copies of the
                # character, d the number's first M characters, s the
                # string cut to M and padded to max(N, M) = M, blanks
                # before it (`<`: after).  The `\N.Ms` form with N above
                # (GOG) is unchanged
                mm = int(ps[1:])
                a = arg(d)
                if d == 'c':
                    if not isinstance(a, int) or isinstance(a, bool):
                        raise K.Refusal('simpos', 'putf/3: \\c of %r' % (a,))
                    out.append(char(a) * mm)
                elif d == 'd':
                    if not isinstance(a, int) or isinstance(a, bool):
                        raise K.Refusal('simpos', 'putf/3: \\d of %r' % (a,))
                    out.append(str(int(a))[:mm])
                else:
                    if not isinstance(a, K.Str):
                        raise K.Refusal('simpos', 'putf/3: \\s of %r' % (a,))
                    # cut by elements, not by the text (a code with no
                    # character is a `<hhhh>` token of 6, kl0.Str)
                    cs = a.codes()[:mm]
                    t = K.Str('')
                    t.set_codes(cs)
                    pad = ' ' * (mm - len(cs))
                    out.append(t.text + pad if left else pad + t.text)
                i = mt.end()
                continue
            if d == 'f' and (mf := re.fullmatch(r'(\d+)\.(\d+)(?:\.(\d+))?', ps)):
                # the parallel GOG (IFS No.53, 2026-12-27): `\N.M.Kf` and
                # `\N.Mf`, a floating-point number (DISPB3.ESP:102, :281,
                # :292 `\6.6.4f`, DS_A_A.ESP:171 `\4.4f`, SCOND.ESP:168
                # `\3.3f`; candidate values and weights): K digits after the
                # point, the text cut to M characters and right-justified in N.
                # Without K the number's text is its decimal form with 7
                # places (single precision, OURS): seqanal (IFS No.68,
                # 2026-12-27), paraw.esp put_parameter/6 `:putf(Win," \\3d \\3d
                # \\4.4f \\4.4f\\n", [PE, NP, CR, MR])` under the title "   PE
                # NP   CR   MR", and MENDELS's `\\4.4f(\\4.4f)`; with 4 columns
                # the row's fields end under the title's, the C reading (M
                # decimals) gives 1.0000 and a row wider than the held 242-dot
                # window.  INFERENCE:
                # N and M as `\N.Md` above; K and the digits OURS (kwic's
                # fncSPutf.esp has no `f`, no held text describes it)
                a = arg(d)
                if isinstance(a, bool) or not isinstance(a, (int, K.Flt)):
                    raise K.Refusal('simpos', 'putf/3: \\f of %r' % (a,))
                v = float(a.value if isinstance(a, K.Flt) else a)
                w, pr, kd = int(mf[1]), int(mf[2]), mf[3]
                t = ('%.*f' % (int(kd), v) if kd else '%.7f' % v)[:pr]
                out.append(t.ljust(w) if left else t.rjust(w))
                i = mt.end()
                continue
            if ps and n is None:
                raise K.Refusal('simpos', 'putf/3: parameters %r in %r not taken' % (ps, fmt))
            if d == 'n':
                out.append('\n' * (1 if n is None else n))
            elif d == 'b':
                out.append(' ' * (1 if n is None else n))
            elif d in ('d', 'i'):
                # sme (IFS, 2026-12-27): `\\i` with no radix, sme_browse.esp
                # set_io_window/4 "...\\i<件>\\n" with a count: radix 10
                # (INFERENCE: window.md's `\\N.M.Ri`, its default)
                a = arg(d)
                # a floating-point number, GOG's analysis (IFS No.52,
                # 2026-12-27): DISPB3.ESP display_cvs/4 `\\s(\\s\\d)` of a
                # candidate's kinkyuudo, 0.0 from CANDIDATE.ESP
                # set_attribute/5 on: the number as putt/2 writes it,
                # INFERENCE (kwic's put_number/6 hands any number to
                # get_number_token/4)
                if isinstance(a, bool) or not isinstance(a, (int, K.Flt)):
                    raise K.Refusal('simpos', 'putf/3: \\%s of %r' % (d, a))
                s = str(int(a)) if isinstance(a, int) else simpos_files.unparse(K, a, who='standard_io_buffer')
                out.append(s if n is None else (s.ljust(n) if left else s.rjust(n)))
            elif d == 's' and n is None and k >= len(args):
                # GOG (IFS No.52, 2026-12-10): a `\s` past the end of the
                # argument list writes nothing.  The held DISPBIG.ESP:306
                # `:putf(W, "\s:\s\s\n", [Label, Value])` (three \s, two
                # arguments) is on the demo's every start (the setup
                # information, display_settei_info/1).  INFERENCE from that
                # held use (the program ran); any other directive with no
                # argument left is still refused
                pass
            elif d == 's' and n is None:
                a = arg(d)
                if not isinstance(a, K.Str):
                    raise K.Refusal('simpos', 'putf/3: \\s of %r' % (a,))
                out.append(a.text)
            elif d == 'f' and n is None:
                # sme (IFS, 2026-12-27): sme_browse.esp gmaps__/2 `\\f` of a
                # Gmap set's score; INFERENCE: as putt/2 writes the number
                a = arg(d)
                if not isinstance(a, K.Flt):
                    raise K.Refusal('simpos', 'putf/3: \\f of %r' % (a,))
                out.append(simpos_files.unparse(K, a, who='standard_io_buffer'))
            elif d == 'q' and n is None:
                # CIL (2026-12-27): the tracer gives its goal window CIL's
                # operators (es_trc.esp set_operator/3, operator_tool
                # add_operator/3) and writes each goal by putf's \q (:651),
                # which the manual shows as `integer(X?)` (tracer.tex)
                a = arg(d)
                out.append(window_written(m, b, a).text if has_pool(m, b)
                           else simpos_files.unparse(K, a, who='standard_io_buffer'))
            elif d == 'x' and n is None:
                # an integer in radix 16 (2026-12-27; INFERENCE from C's):
                # pimfep##remote_pimfep_executor @372, the bytes of an address
                # in "Request:\\x.\\x.\\x.\\x.\\d"
                a = arg(d)
                if not isinstance(a, int) or isinstance(a, bool):
                    raise K.Refusal('simpos', 'putf/3: \\x of %r' % (a,))
                out.append('%x' % (a & 0xffffffff))
            elif d == 'c' and n is None:
                a = arg(d)
                if not isinstance(a, int):
                    raise K.Refusal('simpos', 'putf/3: \\c of %r' % (a,))
                out.append(char(a))
            else:
                raise K.Refusal('simpos', 'putf/3: directive %r in %r not stood in' % (mt.group(0), fmt))
            i = mt.end()
        return ''.join(out)

    def out_putf(m, fi, ai, si):
        """standard_output_file putf/2, putf/3 -- LABELS: the formatted
        text added to the file's text as it is (no newline of its own)"""
        s = K.deref(m.x[si])
        if not isinstance(s, K.Instance) or s.cid != 'simpos##standard_output_file':
            raise K.Refusal('simpos', 'standard_output_file putf: receiver %r' % (s,))
        if m.get_slot(s, 'closed'):
            raise K.Refusal('simpos', 'standard_output_file putf after close_output/1')
        txt = formatted(m, 'standard_output_file', m.x[fi], m.x[ai] if ai is not None else K.NIL)
        new = K.Str('')
        new.set_codes(K.deref(m.get_slot(s, 'text')).codes() + esp_reader.text_codes(K, txt))
        m.set_slot(s, 'text', new)
        return m.proceed()

    def in_getc(m):
        """:getc(In, ^Code) -- LABELS: the next character's code, the
        stream's character position (`chars`, getl/2's) moved past it"""
        s = K.deref(m.x[1])
        if not isinstance(s, K.Instance) or s.cid != 'simpos##standard_input_file':
            raise K.Refusal('simpos', 'standard_input_file getc/2: receiver %r' % (s,))
        f = m.get_slot(s, 'file')
        txt = m.get_slot(f, 'contents') if isinstance(f, K.Instance) else None
        if not isinstance(txt, K.Str):
            raise K.Refusal('simpos', 'standard_input_file getc/2: %r holds no contents here' % (f,))
        codes = txt.code_list()
        at = m.get_slot(s, 'chars')
        if at >= len(codes):
            return m.fail()
        m.set_slot(s, 'chars', at + 1)
        return m.proceed() if m.unify(m.x[0], codes[at]) else m.fail()

    models[('simpos##standard_input_file', 'instance', 'getc', 2)] = in_getc

    def is_control(m):
        """:is_control(#character, Code) -- LABELS"""
        x = K.deref(m.x[0])
        return m.proceed() if isinstance(x, int) and (0 <= x < 32 or x == 127) else m.fail()

    def to_lowercase(m):
        """:to_lowercase(#character, Code, ^Small) -- LABELS"""
        x = K.deref(m.x[0])
        if isinstance(x, int) and (0x2341 <= x <= 0x235a or 0x41 <= x <= 0x5a):
            return m.proceed() if m.unify(m.x[1], x + 0x20) else m.fail()
        return m.fail()

    models[('simpos##character', 'class', 'is_control', 2)] = is_control
    models[('simpos##character', 'class', 'to_lowercase', 3)] = to_lowercase
    models[('simpos##standard_output_file', 'instance', 'putf', 2)] = lambda m: out_putf(m, 0, None, 1)
    models[('simpos##standard_output_file', 'instance', 'putf', 3)] = lambda m: out_putf(m, 0, 1, 2)

    def putc2(m):
        """:putc(Buf, Code) -- one character (LABELS)"""
        b = buf(m, 1)
        c = K.deref(m.x[0])
        if not isinstance(c, int) or isinstance(c, bool):
            raise K.Refusal('unbound argument' if isinstance(c, K.Var) else 'simpos',
                            'standard_io_buffer putc/2 of %r' % (c,))
        set_text(m, b, text(m, b) + char(c))
        return m.proceed()

    def char(c):
        """the buffer text's character for code C (10 the newline)"""
        if c == 10:
            return '\n'
        s = K.Str('')
        s.set_codes([c])
        return s.text

    def text_string(m):
        """:text_string(Buf, ^String) -- OURS: the buffer's whole text, a
        newline code 10 (esp_reader.text_codes)"""
        b = buf(m, 1)
        s = K.Str('')
        s.set_codes(esp_reader.text_codes(K, text(m, b)))
        return m.proceed() if m.unify(m.x[0], s) else m.fail()

    def make_class_object(m):
        """:make_class_object(#library, Name) -- LABELS.  CHAL: control.esp
        do/2 `:make_class_object(#library, solver)` before
        `:get_class_object(#library, solver, Solver)`; exe/4 the same for
        `solver(X)`.  Every class here is loaded with its object (OURS), so
        a class this library has succeeds and any other is refused, as
        get_class_object/3 refuses one (kl0 library_get_class_object).
        The name may be the term '##'(P, N), as check_info/3 and
        get_class_object/3 take it (K.class_atom_name, F6 tenth): cil
        ms_cdn.esp get_class/2 (:65-70, HELD) sends `Capsule##Module` made
        by mid_to_cid/2 (:90-92) to all three (CIL, 2026-12-15)."""
        name = K.deref(m.x[0])
        cname = K.class_atom_name(name)
        if cname is None:
            raise K.Refusal('unbound argument' if isinstance(name, K.Var) else 'simpos',
                            'library make_class_object/2 on %r' % (name,))
        if m.lib_class_named(cname) is None:
            raise K.Refusal('simpos', 'library make_class_object/2: %s is not loaded' % cname)
        return m.proceed()

    def current_directory(m):
        """:current_directory(#directory, _, ^Dir) -- LABELS"""
        _aliases, default = m.world_aliases()
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        if default is not None and default.startswith('>'):
            # a default change_directory/3 set (KNOV, OURS representation)
            node = m.fs_walk(root, default[1:])
        else:
            node = m.fs_lookup(root, default + ':', 0) if default is not None else None
        if not isinstance(node, K.Instance):
            raise K.Refusal('simpos', 'directory current_directory/3: no default directory (world default %r)'
                            % (default,))
        name = K.deref(m.get_slot(node, 'full_name'))
        if not isinstance(name, K.Str):
            raise K.Refusal('simpos', 'directory current_directory/3: full name %r' % (name,))
        return m.proceed() if m.unify(m.x[0], node) and m.unify(m.x[1], name) else m.fail()

    def world_of(m):
        run = m.get_slot(K.ClassRef(K.PROCESS), 'current')
        w = m.get_slot(run, 'world') if isinstance(run, K.Instance) else 0
        if not isinstance(w, K.Instance):
            raise K.Refusal('simpos', 'directory change_directory/3: the process has no world')
        return w

    def change_directory(m):
        """:change_directory(#directory, Path, ^Previous) -- LABELS"""
        w = world_of(m)
        old = K.deref(m.get_slot(w, 'default'))
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        login = getattr(m, 'login_defaults', None)
        if login is None:
            login = m.login_defaults = {}
        login.setdefault(id(w), old)
        path = K.deref(m.x[0])
        if isinstance(path, K.Atom) and path.name == 'default':
            new = login[id(w)]
        elif isinstance(path, K.Str):
            node = m.fs_lookup(root, path.text, 0)
            if not isinstance(node, K.Instance) or node.cid != 'simpos##directory':
                return m.fail()
            new = K.Str('>' + K.deref(m.get_slot(node, 'full_name')).text.lstrip('>'))
        else:
            raise K.Refusal('unbound argument' if isinstance(path, K.Var) else 'simpos',
                            'directory change_directory/3 on %r' % (path,))
        m.set_slot(w, 'default', new)
        prev = K.Str(old.text if isinstance(old, K.Str) else '')
        return m.proceed() if m.unify(m.x[1], prev) else m.fail()

    def find4(m):
        """:find(Dir, Name, ^Object, ^FullName) -- LABELS"""
        d = K.deref(m.x[3])              # the receiver is last
        name = K.deref(m.x[0])
        if not isinstance(d, K.Instance) or not isinstance(name, K.Str):
            raise K.Refusal('simpos', 'directory find/4 on %r, %r' % (d, name))
        node = m.fs_walk(d, name.text)
        if node is None:
            return m.fail()
        full = K.deref(m.get_slot(node, 'full_name'))
        if m.unify(m.x[1], node) and m.unify(m.x[2], K.Str(full.text if isinstance(full, K.Str) else '')):
            return m.proceed()
        return m.fail()

    def retrieve_with_wildcard(m):
        """:retrieve_with_wildcard(#directory, ^Files, Pattern, ^Path) -- LABELS"""
        import fnmatch
        pat = K.deref(m.x[1])
        if not isinstance(pat, K.Str):
            raise K.Refusal('unbound argument' if isinstance(pat, K.Var) else 'simpos',
                            'directory retrieve_with_wildcard/4 on %r' % (pat,))
        text_ = pat.text
        cut = max(text_.rfind('>'), text_.rfind(':'))
        dpart, npart = text_[:cut + 1], text_[cut + 1:]
        if npart.endswith('.*') and npart.count('.') >= 2:
            # NAME.TYPE.VERSION, the version any (cbcdss, 2026-12-27:
            # compile_r.kl1:25 "car>data>system>*.exe.*", trans.kl1:44
            # "*.rule.*", sent to str_io_dev.esp:263-268): the newest of each
            # name, as with no version (INFERENCE; the files' full names are
            # NAME.TYPE.VERSION, HELD)
            npart = npart[:-2]
        root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
        d = m.fs_lookup(root, dpart.rstrip('>') if dpart.endswith('>') and len(dpart) > 1 else dpart, 0)
        if not isinstance(d, K.Instance) or d.cid != 'simpos##directory':
            return m.proceed() if m.unify(m.x[0], K.NIL) else m.fail()
        seen, hits = set(), []
        t = K.deref(m.get_slot(d, 'entries'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            name, obj = K.deref(e.args[0]).text, K.deref(e.args[1])
            if name not in seen and fnmatch.fnmatchcase(name, npart):
                seen.add(name)
                hits.append((name, obj))
            t = K.deref(t.args[1])
        out = K.NIL
        for name, obj in sorted(hits, reverse=True):
            out = K.Cons(K.Vec([K.Str(name), obj]), out)
        full = K.deref(m.get_slot(d, 'full_name'))
        path = K.Str(full.text if isinstance(full, K.Str) else '')
        return m.proceed() if m.unify(m.x[0], out) and m.unify(m.x[2], path) else m.fail()

    # -- library_utility assert/asserta/retract/retract_all (utter) -------
    def dyn_class(m, what):
        c = K.deref(m.x[0])
        if (isinstance(c, K.Vec) and len(c.args) == 3 and K.deref(c.args[0]) == K.Atom('##')
                and isinstance(K.deref(c.args[1]), K.Atom) and isinstance(K.deref(c.args[2]), K.Atom)):
            # PAPYRUS (2026-12-10): the class as the term Package##Name
            # (papyrus_library assert_data/4 with the id the definition
            # compiler builds, demo/DATA_BASE/compile.esp.1), read as the
            # id 'Package##Name' (INFERENCE, as library get_class_object/3).
            # COGITO (sum, 2026-12-10) names cogito_v32##dynamic so too
            # (inp.v32 init_meaning/0; USAGE, 155 uses in the .v32 files)
            c = K.Atom('%s##%s' % (K.deref(c.args[1]).name, K.deref(c.args[2]).name))
        if not isinstance(c, K.Atom):
            raise K.Refusal('unbound argument' if isinstance(c, K.Var) else 'simpos',
                            'library_utility %s on %r' % (what, c))
        # PAPYRUS's Save (2026-12-27; my_save.esp:20-27, 33-43) asserts into the
        # class catalogue/3 has just answered, by its bare name, which other
        # packages may hold too: the class just catalogued.  INFERENCE, as
        # librarian_simpos entry_named and check_info/3 read a bare name
        cur = getattr(m, 'catalogue_current', None)
        if '##' not in c.name and cur and cur.split('##', 1)[1] == c.name and cur in m.lib.templates:
            return cur
        cid = m.lib_class_named(c.name)
        if cid is None:
            raise K.Refusal('simpos', 'library_utility %s: class %s is not loaded' % (what, c.name))
        return cid

    # the back-quote `` as an atom: espc's name, and the held compiler's
    # (the JIS code 2146 twice, papyrus.pak.1's symbol table, MEASURED)
    BACKQUOTE = ('``', '<2146><2146>')

    def unquoted(t):
        """T with each ``(X) in it read as X.  PAPYRUS (IFS No.23,
        2026-12-10): the held papyrus_library assert_data/4 and
        retract_data/4 send `:assert(Class,Name,``(data(``(L),``(R))))`
        (demo/DATA_BASE/library.esp.1:190-201); ``(T) suppresses every
        macro in T (TM-388 p.71, PRINTED), so the inner ``(L) reaches
        assert/3 as the structure ``(L) (in the held compiled code too).
        INFERENCE: SIMPOS's assert/3 expanded the clause's macros as a
        compile does, the inner ``(L) giving L unexpanded (else no lookup
        `:data(Sigma,true,T)`, demo/CC/cc_main.esp.1:167, could find what
        was asserted).  OURS: a copy is made only where a ``(X) is found"""
        t = K.deref(t)
        if isinstance(t, K.Vec):
            f = K.deref(t.args[0])
            if len(t.args) == 2 and isinstance(f, K.Atom) and f.name in BACKQUOTE:
                return unquoted(t.args[1])
            el = [unquoted(a) for a in t.args]
            return t if all(a is K.deref(b) for a, b in zip(el, t.args)) else K.Vec(el)
        if isinstance(t, K.Cons):
            h, r = unquoted(t.args[0]), unquoted(t.args[1])
            return t if (h is K.deref(t.args[0]) and r is K.deref(t.args[1])) else K.Cons(h, r)
        return t

    def dyn_key(m, cid, t, what):
        t = K.deref(t)
        if isinstance(t, K.Vec) and isinstance(K.deref(t.args[0]), K.Atom):
            name, n = K.deref(t.args[0]).name, len(t.args) - 1
        elif isinstance(t, K.Atom):
            name, n = t.name, 0
        else:
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'library_utility %s: clause %r' % (what, t))
        if name == ':-' and n == 2:
            # a rule: kept under its head, its body run by the interpreter
            # (S6, 2026-12-27; kl0 dynclause, standin/interpreter.esp)
            return dyn_key(m, cid, t.args[1], what)
        return (cid, name, n)

    def kind_of(clause):
        t = K.deref(clause)
        return 'rule' if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom(':-') else 'fact'

    def asserted(front):
        def model(m):
            """:assert(a)(#library_utility, Class, Clause) -- LABELS"""
            what = 'asserta/3' if front else 'assert/3'
            cid = dyn_class(m, what)
            clause = unquoted(m.x[1])
            key = dyn_key(m, cid, clause, what)
            e = (kind_of(clause), K.copy_fresh(clause, {}, False))
            st = K.dynamic_store(m.lib).setdefault(key, [])
            st.insert(0, e) if front else st.append(e)
            return m.proceed()
        return model

    def retract3(m):
        """:retract(#library_utility, Class, Clause) -- LABELS"""
        cid = dyn_class(m, 'retract/3')
        clause = unquoted(m.x[1])
        key = dyn_key(m, cid, clause, 'retract/3')
        st = K.dynamic_store(m.lib).get(key, [])
        for i, e in enumerate(st):
            if e[0] != kind_of(clause):
                continue
            mark = len(m.trail)
            if m.unify(clause, K.copy_fresh(e[1], {}, False)):
                del st[i]
                return m.proceed()
            while len(m.trail) > mark:
                m.trail.pop().ref = None
        return m.fail()

    def retract_all4(m):
        """:retract_all(#library_utility, Class, Name, Arity) -- LABELS"""
        cid = dyn_class(m, 'retract_all/4')
        name, n = K.deref(m.x[1]), K.deref(m.x[2])
        if not isinstance(name, K.Atom) or not isinstance(n, int):
            raise K.Refusal('simpos', 'library_utility retract_all/4 on %r/%r' % (name, n))
        st = K.dynamic_store(m.lib)
        if (cid, name.name, n) in st:
            st[(cid, name.name, n)] = [e for e in st[(cid, name.name, n)] if e[0] == 'code']
        return m.proceed()

    def get_class_names(m):
        """:get_class_names(UT, Package, all, ^Names) -- LABELS"""
        p, kind = K.deref(m.x[0]), K.deref(m.x[1])
        if not isinstance(p, K.Atom) or not (isinstance(kind, K.Atom) and kind.name == 'all'):
            raise K.Refusal('unbound argument' if isinstance(p, K.Var) else 'simpos',
                            'library_utility get_class_names/4 on %r, %r' % (p, kind))
        out = K.NIL
        for c in reversed([c for c in m.lib.templates if c.split('##', 1)[0] == p.name]):
            out = K.Cons(K.Atom(c.split('##', 1)[1]), out)
        return m.proceed() if m.unify(m.x[2], out) else m.fail()

    def term_to_string(m):
        """:term_to_string(UT, Term, ^String) -- LABELS"""
        import simpos_files
        s = K.Str('')
        s.set_codes(esp_reader.text_codes(K, simpos_files.unparse(K, m.x[0], who='library_utility')))
        return m.proceed() if m.unify(m.x[1], s) else m.fail()

    def string_to_term(m):
        """:string_to_term(UT, String, ^Term) -- LABELS"""
        import mendels_simpos
        import simpos_fs
        st = K.deref(m.x[0])
        if not isinstance(st, K.Str):
            raise K.Refusal('unbound argument' if isinstance(st, K.Var) else 'simpos',
                            'library_utility string_to_term/3 on %r' % (st,))
        try:
            r = mendels_simpos.read_one(K, simpos_fs.text_of(st.codes()))
        except ValueError:
            return m.fail()
        if r is None:
            return m.fail()
        return m.proceed() if m.unify(m.x[1], r[0]) else m.fail()

    U = 'simpos##library_utility'
    models[(U, 'instance', 'term_to_string', 3)] = term_to_string
    models[(U, 'instance', 'string_to_term', 3)] = string_to_term
    models[(U, 'instance', 'get_class_names', 4)] = get_class_names
    models[(U, 'class', 'assert', 3)] = asserted(False)
    models[(U, 'class', 'asserta', 3)] = asserted(True)
    models[(U, 'class', 'assertz', 3)] = asserted(False)      # COGITO (sum, 2026-12-10)
    models[(U, 'class', 'retract', 3)] = retract3
    models[(U, 'class', 'retract_all', 4)] = retract_all4
    models[('simpos##directory', 'class', 'retrieve_with_wildcard', 4)] = retrieve_with_wildcard
    models[('simpos##directory', 'class', 'change_directory', 3)] = change_directory
    models[('simpos##directory', 'instance', 'find', 4)] = find4

    def end_of_input(m):
        """:end_of_input(Buf) -- LABELS"""
        b = buf(m, 0)
        pos = K.deref(m.get_slot(b, 'position'))
        rest = text(m, b)[pos if isinstance(pos, int) else 0:]
        rest = re.sub(r'%[^\n]*', '', rest)
        return m.proceed() if not rest.strip() else m.fail()

    models[('simpos##standard_io_buffer', 'instance', 'end_of_input', 1)] = end_of_input
    def unparsing_entries(m, pool):
        """[(Op, Type, Priority)] of operator_pool POOL, newest first (kl0
        input_pool's form, read from the pool itself)"""
        out, t = [], K.deref(m.get_slot(pool, 'operators'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            t = K.deref(t.args[1])
            op, typ, prio = [K.deref(x) for x in (e.args[0], K.deref(e.args[1]).args[0],
                                                  K.deref(K.deref(e.args[1]).args[1]).args[0])]
            out.append((op.name, typ.name, prio))
        return out

    def has_pool(m, b):
        return isinstance(b, K.Instance) and any(
            isinstance(K.deref(m.get_slot(b, k)), K.Instance) for k in ('operators', 'unparsing_operators'))

    def window_written(m, w, t, names=None):
        """the text pmacs_window putt writes for T in W: the pool's
        operators over simpos_files.write_ops(), the newest entry of a
        name and kind winning (as esp_reader.op_table reads); NAMES as
        simpos_files.unparse's"""
        import simpos_files
        pool = m.input_pool(w) if isinstance(w, K.Instance) else None
        # PAPYRUS (2026-12-10): a window or buffer given an unparsing pool
        # (standin/pmacs_window.esp, standard_io_buffer.esp
        # set_unparsing_operator/2, slot `unparsing_operators`) writes with
        # that pool, not its parsing one (OURS: the held papyrus##
        # pretty_printer sizes a term in its temporary buffer, given the
        # window's unparsing pool, pretty.esp.1:20-30, 208-211)
        if isinstance(w, K.Instance):
            try:
                u = K.deref(m.get_slot(w, 'unparsing_operators'))
            except Exception:
                u = None
            if isinstance(u, K.Instance):
                pool = unparsing_entries(m, u)
        ops = {k: dict(v) for k, v in simpos_files.write_ops().items()}
        for name, typ, pr in reversed(pool or []):
            if name in (',', '|'):
                continue
            ops.setdefault(name, {})[esp_reader.kind_of(typ)] = (pr, typ)
        # KNOV (2026-12-09): a window sent unquote_atom/1 writes atoms bare
        # (standin/pmacs_window.esp, INFERENCE there)
        quote = True
        if isinstance(w, K.Instance):
            try:
                q = K.deref(m.get_slot(w, 'quote_atom'))
                quote = not (isinstance(q, K.Atom) and q.name == 'off')
            except Exception:
                quote = True
        s = K.Str('')
        s.set_codes(esp_reader.text_codes(K, simpos_files.unparse(K, t, who='pmacs_window', ops=ops,
                                                                  quote=quote, names=names)))
        return s

    def term_text(m):
        """:term_text(#pmacs_window, W, Term, ^String) -- LABELS"""
        s = window_written(m, K.deref(m.x[0]), m.x[1])
        return m.proceed() if m.unify(m.x[2], s) else m.fail()

    def term_text6(m):
        """:term_text(#pmacs_window, W, Term, VarsIn, ^VarsOut, ^String) --
        LABELS.  The table as standard_output_file putt/4's
        (simpos_files.output_putt4)."""
        import simpos_files
        names, t = [], K.deref(m.x[2])
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not (isinstance(e, K.Vec) and len(e.args) == 2 and isinstance(K.deref(e.args[0]), K.Str)):
                raise K.Refusal('simpos', 'pmacs_window putt/4: table entry %r' % (e,))
            v = K.deref(e.args[1])
            if isinstance(v, K.Var):
                names.append((v, K.deref(e.args[0]).text))
            t = K.deref(t.args[1])
        if not (isinstance(t, K.Atom) and t.name == '[]'):
            raise K.Refusal('unbound argument' if isinstance(t, K.Var) else 'simpos',
                            'pmacs_window putt/4: table %r' % (t,))
        given = simpos_files.putt_names(K, m.x[1], names)
        s = window_written(m, K.deref(m.x[0]), m.x[1], names + given)
        out = m.x[2]
        for var, name in reversed(given):
            out = K.Cons(K.Vec([K.Str(name), var]), out)
        return m.proceed() if m.unify(m.x[3], out) and m.unify(m.x[4], s) else m.fail()

    def pool_ops(m, pool):
        """the operator table of operator_pool POOL (esp_reader.op_table of
        its entries) less the names its remove_operator/2 took out and did
        not add again (OURS)"""
        if not isinstance(pool, K.Instance):
            raise K.Refusal('unbound argument' if isinstance(pool, K.Var) else 'simpos',
                            'operator_pool: receiver %r' % (pool,))
        entries, t = [], K.deref(m.get_slot(pool, 'operators'))
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            t = K.deref(t.args[1])
            op, typ, prio = [K.deref(x) for x in (e.args[0], K.deref(e.args[1]).args[0],
                                                  K.deref(K.deref(e.args[1]).args[1]).args[0])]
            entries.append((op.name, typ.name, prio))
        ops = esp_reader.op_table(entries)
        added = {n for n, _t, _p in entries}
        t = K.deref(m.get_slot(pool, 'removed'))
        while isinstance(t, K.Cons):
            n = K.deref(t.args[0])
            t = K.deref(t.args[1])
            if isinstance(n, K.Atom) and n.name not in added:
                ops.pop(n.name, None)
        return ops

    def op_name(m, i):
        n = K.deref(m.x[i])
        if isinstance(n, K.Var):
            raise K.Refusal('unbound argument', 'operator_pool: the operator name')
        return n.name if isinstance(n, K.Atom) else None

    def pool_operator(m):
        """:operator(Pool, Name, ^Type, ^Priority) -- LABELS"""
        name = op_name(m, 0)
        kinds = pool_ops(m, K.deref(m.x[3])).get(name, {}) if name is not None else {}
        for kind in ('infix', 'prefix', 'postfix'):
            if kind in kinds:
                p, typ = kinds[kind]
                return m.proceed() if m.unify(m.x[1], K.Atom(typ)) and m.unify(m.x[2], p) else m.fail()
        return m.fail()

    def pool_is(kind):
        def is_kind(m):
            name = op_name(m, 0)
            ok = name is not None and kind in pool_ops(m, K.deref(m.x[1])).get(name, {})
            return m.proceed() if ok else m.fail()
        return is_kind

    models[('simpos##operator_pool', 'instance', 'operator', 4)] = pool_operator
    models[('simpos##operator_pool', 'instance', 'is_prefix', 2)] = pool_is('prefix')
    models[('simpos##operator_pool', 'instance', 'is_infix', 2)] = pool_is('infix')
    models[('simpos##pmacs_window', 'class', 'term_text', 4)] = term_text
    models[('simpos##pmacs_window', 'class', 'term_text', 6)] = term_text6
    models[('simpos##directory', 'class', 'current_directory', 3)] = current_directory
    models[('simpos##library', 'class', 'make_class_object', 2)] = make_class_object
    models[('simpos##pmacs_window', 'class', 'term_of_line', 6)] = term_of_line
    C = 'simpos##standard_io_buffer'
    models[(C, 'instance', 'putf', 3)] = putf3
    models[(C, 'instance', 'putf', 2)] = putf2
    if (C, 'instance', 'getb', 3) not in models:
        models[(C, 'instance', 'getb', 3)] = getb3
    models[(C, 'instance', 'putc', 2)] = putc2
    models[(C, 'instance', 'text_string', 2)] = text_string

    # the file manipulator, the Librarian's further commands, the spooler
    # (2026-12-10): psi/tools_simpos.py, its own models (psi/kl0.py is not
    # edited)
    import tools_simpos
    tools_simpos.install(models, K)
    # the shell and the debugger (2026-12-10): their models (psi/simpos_shell.py)
    import simpos_shell
    simpos_shell.install(models, K)
    # the interpreter (S6, 2026-12-27): psi/interp_simpos.py
    import interp_simpos
    interp_simpos.install(models, K)
