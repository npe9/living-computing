#!/usr/bin/env python3
"""B3a and B3b (docs/run_everything_plan.md section 5, Lane C items 2-3):
the PDSS V2.52.20 program sets of the oracle runner (oracle_suite.py).

    pdss_test     the 80 programs of PDSS test/ (ref/pdss/src/test/)
    pdss_sample   the jobs of PDSS sample/ (ref/pdss/src/sample/) that
                  ref/pdss/jobs.txt runs, plus kl1cmp (two files, no
                  golden)

THE SOURCES are the in-tree PDSS distribution ref/pdss/src/ (ICOT Free
Software, ref/pdss/src/COPYRIGHT, NO WARRANTY), pristine for test/ and
sample/: each served file is checked against ref/pdss/pristine.sha256
(--check).  The goals are ref/pdss/jobs.txt's, the ones PDSS's own
conformance run (ref/pdss/conformance.sh) types and records in
ref/pdss/golden/.

THE PORT (OURS), two rules for every test/ program and nothing else,
both outside strings and comments:
  put_console(X) -> display_console(X)      (below)
  substring(...) -> builtin#substring(...), and set_substring(...) ->
      builtin#set_substring(...)  (b_string, b_string_s, b_string_e:
      PDSS's built-ins substring/5 and set_substring/4 are PIMOS pseudo
      built-ins, written builtin#NAME (held shell/utils/rmdir.kl1:76,
      server/login/login/int.kl1:34); OBSERVED without them: `undefined
      predicate found : substring/ 5`, then `set_substring/ 4`)
A program that names 'Sho-en' (16 test/ programs) or file:create
(sample/check) gets the OURS shim ref/pimm/oracle_pdss_shim.kl1
compiled before it (see its header).
PDSS's put_console/1 is a PIMOS guard built-in too (e-builtin.tex
1446-1455: "If X is an integer ... the corresponding character is
displayed in the CSP window ... no LF"; the held compiler's
library/compiler/blt.kl1:294 and assembler inst_tab.kl1:138, op 7d), but
the reference model does not execute it (pimm.py has no i_put_console;
docs/kl1_model_status.md "console and I/O"), and pimm.py is not changed
here.  display_console/1 (op 7f, the same operand form, blt.kl1:302,
also a guard built-in that never suspends on a bound X and never fails)
is executed, and pimm.py traces what it is given (`C` and `S` events,
i_display_console).  The runner keeps those events and reads them as
put_console would have shown them: an integer as its ASCII character, an
8-bit string as its bytes, no line feed added (PDSS emulator
blt_system.c blt_put_console; any other value shows nothing).  So the
text is what PDSS's console showed, made from the machine's own trace;
the call happens where the program's guard makes it, in the same order.
The count of calls changed is pinned per program (PUT_CONSOLE, plus 1000
per substring) and re-counted by --check.  Every test/ program is otherwise held text:
its `:- public` line is its own, the PDSS macros it uses (ascii#, c#,
key#lf, 16#) are PIMOS macros too (e-syntax.tex 520-552).  The sample/
programs are served unchanged (none uses put_console).

`stat(M:G)` (PDSS's listener command: run G and print "Total of N
reductions") is the Listener's `statistics.` line, typed once, and then
`M:G.`, as for the KLIC set: no KL1 stands in for it.

THE ORACLES.
  test/    The program's header comment (ICOT's own: a title line, then
           one line per instruction group with one letter per passed
           check, `*` for a failed one; ref/pdss/check_headers.py header()),
           compared exactly with the console text (lines joined, a final
           LF).  PDSS's own console text (golden/t_NAME.out,
           check_headers.console()) is the second oracle and is kept as a
           field; seven programs differ from their header on PDSS itself
           (ref/pdss/headers_expected.txt).  Outcomes as the KLIC set's,
           and MATCHES-PDSS: equal to PDSS's console text, not to the
           header (the header is stale, or PDSS's own behaviour; the reason
           is headers_expected.txt's).  The Listener's window must show
           nothing between the goal's prompt and its statistics (all of a
           test's output is the console's).
  sample/  golden/s_JOB.out, the Listener's output of each goal (the
           window's text between the goal's prompt and its statistics)
           against PDSS's (between `| ?- ` and `Total of`, the collector's
           reports taken out as gcblind.py does).  For most samples that
           text is empty, and MATCHES says only that the program compiled,
           loaded and ran to its end; PDSS's reduction count is kept beside
           the Listener's and never compared.  Three kinds have no oracle
           this runner can compare byte for byte (ORACLE_KIND): `deadlock`
           (dead, check: the golden is PDSS's own deadlock detector's
           report, in words PIMOS's deadlock exception (e-shoen.tex
           636-676, types 10-14) does not share; since 2026-12-04 pimm.py
           reports it, and oracle_suite.py deadlock_outcome compares the
           Listener's first report with PDSS's by kind and predicate:
           DEADLOCK or DEADLOCK-DIFFERS; SUSPENDS when the goal never
           ends with no report, nothing left to run), `none`
           (bestpath: PDSS's run aborts, module bp is not in the
           distribution; kl1cmp: no golden).  Their outcome is NO-ORACLE
           when the goal ends with no failure, else STOPS, with what
           happened.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
PDSS = os.path.join(PIM, 'ref', 'pdss')
SRC = os.path.join(PDSS, 'src')
GOLDEN = os.path.join(PDSS, 'golden')

sys.path.insert(0, PDSS)
import check_headers  # noqa: E402

PUT = re.compile(r'\bput_console\(')
# PDSS built-ins that PIMOS writes builtin#NAME (held shell/utils/rmdir.kl1:76
# builtin#substring/5, server/login/login/int.kl1:34 builtin#set_substring/4)
BUILTIN_HASH = ('substring', 'set_substring', 'append_string')
SHIM = os.path.join(HERE, 'oracle_pdss_shim.kl1')
# a program that names one of the shim's modules gets the shim compiled first
# (bup names window:create too, and compiles without it: OBSERVED run1;
# check.kl1, which names file:create as well, does not)
SHIM_USE = re.compile(r"'Sho-en':|\bfile:create\(")


def read(rel):
    with open(os.path.join(SRC, rel), 'rb') as f:
        return f.read()


def pristine():
    out = {}
    with open(os.path.join(PDSS, 'pristine.sha256')) as f:
        for line in f:
            s, p = line.split()
            out[p] = s
    return out


def convert(text):
    """(text, n): outside a "string", a 'quoted atom' and a % or /*
    comment, every put_console( made display_console(, and every
    substring( and set_substring( builtin#substring( and
    builtin#set_substring(; n the number of the first plus 1000 times
    the number of the others"""
    out, i, n, L = [], 0, 0, len(text)
    while i < L:
        c = text[i]
        if c == '%':
            j = text.find('\n', i)
            j = L if j < 0 else j
        elif c == '/' and text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = L if j < 0 else j + 2
        elif c in '"\'':
            j = i + 1
            while j < L:
                if text[j] == c:
                    if j + 1 < L and text[j + 1] == c:
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
        elif c == 'p' and PUT.match(text, i) and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in '_#:')):
            out.append('display_console(')
            n += 1
            i += len('put_console(')
            continue
        elif c in 'sa' and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in '_#:')) and \
                any(text.startswith(b + '(', i) for b in BUILTIN_HASH):
            b = next(b for b in BUILTIN_HASH if text.startswith(b + '(', i))
            out.append('builtin#' + b + '(')
            n += 1000
            i += len(b) + 1
            continue
        else:
            j = i + 1
        out.append(text[i:j])
        i = j
    return ''.join(out), n


def parse_jobs():
    """ref/pdss/jobs.txt: JOB|FILE|LINE, the t_ and s_ jobs: JOB ->
    (FILE, [goal, ...]); stat(G). is G."""
    out = {}
    with open(os.path.join(PDSS, 'jobs.txt')) as f:
        for line in f:
            line = line.rstrip('\n')
            if not line or line.startswith('#') or not line.startswith(('t_', 's_')):
                continue
            job, fn, typed = line.split('|')
            goals = []
            for g in re.findall(r'(\S.*?\.)(?=\s|$)', typed):
                mm = re.match(r'stat\((.*)\)\.$', g)
                goals.append((mm.group(1) + '.') if mm else g)
            out[job] = (fn, goals)
    return out


def module_of(text):
    return re.findall(r'^:- module ([a-z_0-9]+)\.', text, re.M)


# ---- the sets ---------------------------------------------------------

# the samples' oracle kinds (see the module's header)
ORACLE_KIND = {'dead': 'deadlock', 'check': 'deadlock', 'bestpath': 'none', 'kl1cmp': 'none'}
SAMPLE_WHY = {
    'deadlock': 'the golden is PDSS\'s own deadlock detector\'s report; PIMOS reports the '
                'same cases as deadlock exceptions (e-shoen.tex types 10-15) in its own words',
    'none': 'no oracle: bestpath\'s PDSS run aborts (module bp is not in the distribution, '
            'golden/s_bestpath.out); kl1cmp has no golden',
}


def _prog(name, set_, files, goals, row, kind=None):
    srcs = ['%s/%s.kl1' % ('test' if set_ == 'pdss_test' else 'sample', f) for f in files]
    texts = [read(s).decode('latin-1') for s in srcs]
    mods = [m for t in texts for m in module_of(t)]
    shim = any(SHIM_USE.search(t) for t in texts)
    return dict(name=name, set=set_, src=srcs[0], srcs=srcs,
                files=(['pdssshim'] if shim else []) + [f + '_b3' for f in files], shim=shim,
                modules=mods, goals=goals, row=row, oracle_kind=kind or 'golden',
                budget=2_000_000_000, edits=[], serve_held=False, note='')


def _sets():
    jobs = parse_jobs()
    test, sample = [], []
    for job, (fn, goals) in sorted(jobs.items()):
        if job.startswith('t_'):
            test.append(_prog(job, 'pdss_test', [fn], goals, 'test/' + fn))
        elif os.path.exists(os.path.join(SRC, 'sample', fn + '.kl1')):
            sample.append(_prog(job, 'pdss_sample', [fn], goals, 'sample/' + fn,
                                ORACLE_KIND.get(fn)))
    # kl1cmp1 and kl1cmp2 are one program (module kl1cmp calls kl1cmp2);
    # jobs.txt does not run it and there is no golden: its four goals
    sample.append(_prog('s_kl1cmp', 'pdss_sample', ['kl1cmp2', 'kl1cmp1'],
                        ['kl1cmp:go1.', 'kl1cmp:go2.', 'kl1cmp:go3.', 'kl1cmp:go4.'],
                        'sample/kl1cmp1', 'none'))
    return test, sample


PDSS_TEST, PDSS_SAMPLE = _sets()

# the number of put_console calls the port makes display_console, per
# test/ program (pinned; --check re-counts)
PUT_CONSOLE = {
    't_b_arith': 114, 't_b_arith_e': 198, 't_b_arith_s': 114, 't_b_atom': 30, 't_b_atom_e': 48,
    't_b_atom_s': 26, 't_b_code': 22, 't_b_code_e': 156, 't_b_code_s': 22, 't_b_f_arith': 84,
    't_b_f_arith_e': 130, 't_b_f_arith_s': 84, 't_b_f_func1': 56, 't_b_f_func1_e': 138,
    't_b_f_func1_s': 56, 't_b_f_func2': 60, 't_b_f_func2_e': 74, 't_b_f_func2_s': 60,
    't_b_f_tfunc': 86, 't_b_f_tfunc_e': 172, 't_b_f_tfunc_s': 86, 't_b_func': 50,
    't_b_func_e': 70, 't_b_func_s': 50, 't_b_logic': 56, 't_b_logic_e': 156, 't_b_logic_s': 56,
    't_b_merge': 12, 't_b_pri_e': 44, 't_b_pri_pro': 30, 't_b_pri_s': 18, 't_b_raise_e': 10,
    't_b_raise_s': 10, 't_b_string': 9054, 't_b_string_e': 3240, 't_b_string_s': 9054,
    't_b_type': 32, 't_b_type_s': 16, 't_b_vector': 32, 't_b_vector_e': 98, 't_b_vector_s': 32,
    't_br_cnst': 50, 't_check_cnst': 111, 't_g_arith': 194, 't_g_comp': 82, 't_g_diff': 124,
    't_g_f_arith': 142, 't_g_f_comp': 82, 't_g_f_func1': 97, 't_g_f_func2': 90,
    't_g_f_tfunc': 122, 't_g_func': 73, 't_g_logic': 85, 't_g_vec_str': 82, 't_get_cnst': 38,
    't_get_cnst_e': 108, 't_get_val': 32, 't_get_val_e': 124, 't_is_type': 99,
    't_jnon_type': 166, 't_jnon_type_s': 117, 't_put_cnst': 30, 't_put_val': 30,
    't_put_var': 58, 't_read_var': 44, 't_reuse': 14, 't_set_cnst': 18, 't_set_val': 30,
    't_set_var': 58, 't_sw_type': 50, 't_test_cnst': 82, 't_type': 114, 't_type_s': 100,
    't_wait_cnst': 92, 't_wait_cnst_s': 82, 't_wait_val': 124, 't_wait_val_s': 178,
    't_write_cnst': 32, 't_write_val': 86, 't_write_var': 158,
}


def serve(p, inject=None):
    """[(home file name, bytes)] for the program: the shim, if it takes
    it, then the port of each file.  inject (an injection,
    oracle_suite.PORT_INJECTIONS) is f(file, text) -> text, given each
    file's text as served ('pdssshim' or the port's name)"""
    out = []
    if p['shim']:
        with open(SHIM, 'rb') as fh:
            text = fh.read().decode('latin-1')
        if inject:
            text = inject('pdssshim', text)
        out.append(('pdssshim.kl1', text.encode('latin-1')))
    for src, f in zip(p['srcs'], [f for f in p['files'] if f != 'pdssshim']):
        text = read(src).decode('latin-1')
        n = 0
        if p['set'] == 'pdss_test':
            text, n = convert(text)
        if inject:
            text = inject(f, text)
        out.append((f + '.kl1', (header(p, src, n) + text).encode('latin-1')))
    return out


def header(p, src, n):
    h = ['%%%% OURS port (B3, ref/pimm/oracle_suite.py, oracle_pdss.py) of PDSS V2.52.20 %s' % src,
         '%% (ICOT Free Software, ref/pdss/src/COPYRIGHT, NO WARRANTY), held in',
         '%% ref/pdss/src/ (pristine.sha256).  Every change from the held text:']
    if n:
        h.append('%%%%   put_console( -> display_console(, %d times (outside strings and comments);' % (n % 1000))
        h.append('%%     the runner reads display_console\'s trace as put_console\'s console text')
        if n >= 1000:
            h.append('%%%%   substring( and set_substring( -> builtin#substring( and builtin#set_substring(,')
            h.append('%%%%     %d times: PDSS\'s built-ins as PIMOS writes them (held shell/utils/rmdir.kl1:76,' % (n // 1000))
            h.append('%%     server/login/login/int.kl1:34)')
    else:
        h.append('%%   none')
    return '\n'.join(h) + '\n'


# ---- the console (the CSP window) -------------------------------------

def console_pieces(csp, lo, hi):
    """the console's calls made from instruction lo up to hi, each as
    put_console shows it: an integer as its character, an 8-bit string as
    its text, anything else nothing (PDSS blt_put_console).  csp is the
    runner's [[instructions, line], ...] of C and S events"""
    import lockstep_cons as cons
    lines = [ln for at, ln in csp if lo <= at < (hi if hi is not None else 1 << 62)]
    out = []
    for x in cons.console(lines):
        if isinstance(x, str):
            out.append(x)
        elif x[0] == 'cell' and (x[1] >> 32) & ~1 == 0:       # INT
            out.append(chr(x[1] & 0xff) if 0 <= (x[1] & 0xffffffff) < 256 else '')
        else:
            out.append('')
    return out


def console_text(csp, lo, hi):
    return ''.join(console_pieces(csp, lo, hi))


# ---- the oracles ------------------------------------------------------

def header_text(p):
    lines = check_headers.header(os.path.join(SRC, p['src']))
    return '\n'.join(lines) + '\n'


GCBLOCK = re.compile(r"\n?GC-\d+ +KL1-Data.*?\nGC Time: N msec\n", re.S)


def golden(p):
    with open(os.path.join(GOLDEN, p['name'] + '.out'), encoding='latin-1') as f:
        return GCBLOCK.sub('', f.read())


def golden_console(p):
    """PDSS's console text of a test/ program (check_headers.console, the
    lines from the title to `Total of`), joined, a final LF"""
    path = os.path.join(GOLDEN, p['name'] + '.out')
    title = check_headers.header(os.path.join(SRC, p['src']))[0]
    lines = check_headers.console(path, title)
    return '\n'.join(lines) + '\n'


def golden_goals(p):
    """[(output, reductions)] of each goal in a sample's golden: the text
    after the goal's `| ?- ` up to `Total of N reductions`"""
    g = golden(p)
    k = g.find('Saving ... done\n\nyes.\n')
    out = []
    for mm in re.finditer(r'\| \?-(?: |\n)?(.*?)Total of (\d+) reductions', g[k:], re.S):
        # a collector's report in the output leaves its line breaks
        # (golden/s_etsmall.out, s_tri.out: `| ?-` then the reports):
        # blank lines are not output
        out.append((re.sub(r'\n\n+', '\n', mm.group(1)).lstrip('\n'), int(mm.group(2))))
    return out


def mismatch_reasons():
    out = {}
    with open(os.path.join(PDSS, 'headers_expected.txt')) as f:
        for line in f:
            if line.strip() and not line.startswith('#'):
                b, why = line.split(None, 1)
                out['t_' + b] = why.strip()
    return out


def sha_ok(p):
    """[(file, problem)] of the program's sources against pristine.sha256"""
    pr = pristine()
    bad = []
    for s in p['srcs']:
        h = hashlib.sha256(read(s)).hexdigest()
        if pr.get(s) != h:
            bad.append((s, 'sha256 %s, pristine %s' % (h[:16], (pr.get(s) or '-')[:16])))
    return bad
