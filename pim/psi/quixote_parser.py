#!/usr/bin/env python3
"""QUIXOTE's held C parser (IFS No.11, src/QF/parser and src/QF/dotsrc: the
program qxt2term) built for this machine, and the terms it makes of the
archive's sample files: psi/quixote_terms.json, what the client sends the
server.

    python3 psi/quixote_parser.py --write        the terms made again
    python3 psi/quixote_parser.py --check        refused if they differ
Needs gcc with -m32 (gcc-multilib) and flex; everything is built in a new
temporary directory, which is removed.

The source is 1993's K&R C for SunOS.  Changes to the copy, each OURS and
none in what a term is:
  - 32 bits, gnu89, NULL written 0 (it is assigned to enumerations);
  - a function first used, then defined static, is made global and hidden
    again in its object file; its own malloc declarations dropped;
  - free() does nothing: it is given the lexer's static strings, which
    SunOS's free bore;
  - KANJI: rule_l.l's lower-char has the archive's own kanji class added
    ({kanji}, defined there and used only in its comment `lower-char
    ([_a-z0-9&] | {kanji})`): sumo.qxt is in kanji, which the Emacs client
    (lex.el) reads and this lexer as released does not."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FLAGS = ['-std=gnu89', '-fcommon', '-w', '-m32', '-include', 'stdlib.h', '-Dfree=nofree_', '-I.', '-I../dotsrc']
HEADERS = ('body idm1 idm2 idm3 idm4 common rm1 rm2 rm3 rm4 wm1 wm2 wm3 wm4 ex1 ex2 ex3 ex4').split()
DOTSRC = 'common hash dotsrc1 dotsrc2 dotsrc3 dotsrc4'.split()
PARSER = 'parse unparse cmmn rule_y qxt2term'.split()
KANJI = ('lower-char\t[a-z]\n', 'lower-char\t([a-z]|{kanji})\n')
HIDDEN = re.compile(r'^(?:static|Private|Local)\b[^;={}()]*\b\w+\s*\((?=)', re.M)


def port(text):
    """a C source for gcc; -> (text, the functions to hide again)"""
    names = set()

    def shown(m):
        names.add(re.search(r'(\w+)\s*\($', m.group(0)).group(1))
        return re.sub(r'^(static|Private|Local)', lambda k: ' ' * len(k.group(0)), m.group(0))
    text = re.sub(r'\bNULL\b', '0', text)
    text = re.sub(r'^(#undef 0|#define 0 .*|char\* +(malloc|calloc)\(\);|extern char \*malloc.*)$', '', text, flags=re.M)
    text = re.sub(r'\(char\s*\*\)\s*(\w+)\s*=(?!=)', r'\1 =', text)
    return HIDDEN.sub(shown, text), names


def build(files, top):
    """qxt2term in the directory TOP; -> its path"""
    def run(cmd, cwd):
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors='replace')
        if r.returncode:
            raise RuntimeError('%s: %s' % (' '.join(cmd[-3:]), r.stderr[:1500]))
    text = {n.split('src/QF/')[1]: raw.decode('latin-1') for n, raw in files.items()
            if re.match(r'src/QF/(dotsrc|parser)/[^/]+\.[chly]$', n)}
    for d in ('dotsrc', 'parser'):
        os.mkdir(os.path.join(top, d))
    lex = text['parser/rule_l.l'].replace('\nint yylineno = 1;\n', '\n')
    assert lex.count(KANJI[0]) == 1
    text['parser/rule_l.l'] = lex.replace(*KANJI)
    text['dotsrc/dotsrc.h'] = ''.join(text['dotsrc/%s.h' % h] for h in HEADERS)
    hide = {}
    for n, t in text.items():
        if n.endswith(('.c', '.h', '.l')):
            t, hide[n] = port(t)
        with open(os.path.join(top, n), 'w', encoding='latin-1') as f:
            f.write(t)
    with open(os.path.join(top, 'parser', 'shim.c'), 'w') as f:
        f.write('void nofree_(void *p) {}\n')
    run(['flex', '-8', '-l', '--yylineno', '-o', 'rule_l.c', 'rule_l.l'], os.path.join(top, 'parser'))
    objects = []
    for d, names in (('dotsrc', DOTSRC), ('parser', PARSER + ['shim'])):
        for n in names:
            cwd, o = os.path.join(top, d), os.path.join(top, d, n + '.o')
            run(['gcc'] + FLAGS + ['-c', n + '.c', '-o', o], cwd)
            if hide.get('%s/%s.c' % (d, n)):
                run(['objcopy'] + ['--localize-symbol=' + x for x in sorted(hide['%s/%s.c' % (d, n)])] + [o], cwd)
            objects.append(o)
    # cmmn.c and common.c both define type_name, is_type and type_error, the
    # same bodies; SunOS's ld took the first from its library
    run(['gcc', '-m32', '-Wl,--allow-multiple-definition', '-o', 'qxt2term'] + objects + ['-lm'], top)
    return os.path.join(top, 'qxt2term')


def terms():
    """{sample: [the program's term, each query's]}"""
    import quixote as Q
    files, out = Q.APP.members(), {}
    with tempfile.TemporaryDirectory() as top:
        exe = build(files, top)

        def term(text):
            r = subprocess.run([exe], input=text.encode('euc_jp'), capture_output=True)
            got = r.stdout.decode('euc_jp').strip()
            if r.returncode or not got.startswith('{'):
                raise ValueError('qxt2term: %r: %r' % (text[:60], r.stderr))
            return got
        for name in Q.SAMPLES:
            text, program = Q.sample(files, name)
            queries = Q.queries(text)
            out[name] = [term('\n'.join(program) + '\n')] + [term(q + '\n') for q in queries]
        # the two queries the later release's demonstration prints with their
        # answers, on the same program (IFS No.79)
        out['demo'] = [term(q + '\n') for q in Q.demo()[0]]
    return out


def main(argv):
    import quixote as Q
    got = dict(source='IFS No.11 sample/*.qxt through its own src/QF/parser qxt2term, by psi/quixote_parser.py',
               terms=terms())
    if '--write' in argv:
        with open(Q.TERMS, 'w') as f:
            json.dump(got, f, ensure_ascii=False, indent=0)
        return 0
    if '--check' in argv:
        with open(Q.TERMS) as f:
            same = json.load(f) == got
        print('quixote_parser: %d terms, %s' % (sum(map(len, got['terms'].values())), 'the same' if same else 'DIFFERENT'))
        return 0 if same else 1
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
