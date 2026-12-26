#!/usr/bin/env python3
"""Re-pin PSI test pins from the tests' own failures (F6 sixteenth, 2026-12-26).

    python3 tools/repin.py [--write] psi/test_a.py [psi/test_b.py ...]
    python3 tools/repin.py [--write] --kl0-count

The second form re-pins ref/psi3/kl0_count.py's PINS from `--check`: for
each `FAIL  pinned: OLD` / `got: NEW` pair, the words that differ (difflib
on the space-split lines) are replaced in the source lines of that pin only
(the pin's string pieces, from the line holding its first 40 characters to
the first line ending in "'," or '",'), and each change is printed.  A pin whose
pieces do not give NEW back afterwards is NOT RE-PINNED.

Runs each test file and reads its unittest failures.  Two kinds of pin are
re-pinned, and nothing else:

- an integer pin: `AssertionError: NEW != OLD` raised at `File F, line N`
  (F the test file): OLD is replaced by NEW on line N when it occurs there
  exactly once;
- the first element of a list pin: `Lists differ: ['NEW', ...] != ['OLD',
  ...]`: the quoted OLD is replaced by NEW in the test file when it occurs
  there exactly once.

Every candidate is printed as `file:line old -> new (delta)`; without
--write nothing is changed.  A failure of any other form is printed as
`NOT RE-PINNED` with its message: it is a finding, not a pin.  Re-run the
tests after --write.
"""
import ast
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(HERE)


def failures(path):
    r = subprocess.run([sys.executable, path], cwd=PIM, capture_output=True, text=True)
    out = r.stdout + r.stderr
    blocks = re.split(r'\n={20,}\n', out)
    for b in blocks:
        m = re.match(r'(FAIL|ERROR): (\S+)', b)
        if m:
            yield m.group(2), b


def plan(path, block):
    ab = os.path.abspath(os.path.join(PIM, path))
    lines = re.findall(r'File "([^"]+)", line (\d+), in ', block)
    line = next((int(n) for f, n in reversed(lines) if os.path.abspath(f) == ab), None)
    m = re.search(r'AssertionError: (-?\d+) != (-?\d+)\s*$', block, re.M)
    if m and line:
        return ('int', line, m.group(2), m.group(1))
    m = re.search(r"AssertionError: Lists differ: \['([^']*)'.* != \['([^']*)'", block)
    if m:
        return ('first', None, m.group(2), m.group(1))
    return None


def kl0_count(write):
    import difflib
    path = os.path.join(PIM, 'ref', 'psi3', 'kl0_count.py')
    r = subprocess.run([sys.executable, path, '--check'], cwd=PIM, capture_output=True, text=True)
    lines = (r.stdout + r.stderr).splitlines()
    pairs = [(a.split('pinned: ', 1)[1], b.split('got: ', 1)[1]) for a, b in zip(lines, lines[1:])
             if a.startswith('FAIL  pinned: ') and b.strip().startswith('got: ')]
    src = open(path, encoding='utf-8').read().split('\n')
    bad = 0
    for old, new in pairs:
        head = old[:40]
        # a pin piece is quoted with ' or, when it holds a ', with " (F6 seventeenth)
        i = next((k for k, x in enumerate(src) if "'" + head in x or '"' + head in x), None)
        if i is None:
            bad += 1
            print('NOT RE-PINNED (pin not found in the source): %s' % old[:100])
            continue
        j = next(k for k in range(i, len(src)) if src[k].rstrip().endswith(("',", '",')))
        ow, nw = old.split(' '), new.split(' ')
        seen = set()
        for tag, a, b, c, d in difflib.SequenceMatcher(None, ow, nw, autojunk=False).get_opcodes():
            if tag == 'equal':
                continue
            if tag != 'replace' or b - a != d - c:
                bad += 1
                print('NOT RE-PINNED (%s, not a word change): %r -> %r' % (tag, ow[a:b], nw[c:d]))
                continue
            for o, n in zip(ow[a:b], nw[c:d]):
                if (o, n) in seen:
                    continue
                seen.add((o, n))
                for k in range(i, j + 1):
                    src[k] = re.sub(r'(?<![\w])%s(?![\w])' % re.escape(o), n, src[k])
                print('%s: %s -> %s' % (head.split(':')[0], o, n))
        got = ast.literal_eval('(' + '\n'.join(src[i:j + 1]).rstrip().rstrip(',') + ')')
        if got != new:
            bad += 1
            print('NOT RE-PINNED (pieces give %r)' % got[:120])
    if write and not bad:
        open(path, 'w', encoding='utf-8').write('\n'.join(src))
    print('repin kl0_count: %d pins, %s, %d not re-pinned' % (len(pairs), 'written' if write and not bad else 'dry run', bad))
    return 1 if bad else 0


def main(argv):
    write = '--write' in argv
    if '--kl0-count' in argv:
        return kl0_count(write)
    bad = 0
    for path in [a for a in argv if not a.startswith('--')]:
        full = os.path.join(PIM, path)
        text = open(full, encoding='utf-8').read()
        src = text.split('\n')
        done = set()
        for name, block in failures(path):
            p = plan(path, block)
            if p is None:
                bad += 1
                msg = [x for x in block.splitlines() if x.strip()][-1]
                print('NOT RE-PINNED %s %s: %s' % (path, name, msg[:200]))
                continue
            kind, line, old, new = p
            if kind == 'int':
                n = len(re.findall(r'(?<![\w.])%s(?![\w.])' % re.escape(old), src[line - 1]))
                if n != 1:
                    bad += 1
                    print('NOT RE-PINNED %s:%d %s: %s occurs %d times on the line' % (path, line, name, old, n))
                    continue
                src[line - 1] = re.sub(r'(?<![\w.])%s(?![\w.])' % re.escape(old), new, src[line - 1])
                print('%s:%d %s: %s -> %s (%+d)' % (path, line, name, old, new, int(new) - int(old)))
            elif (old, new) in done:
                print('%s %s: %r -> %r (the same pin, above)' % (path, name, old, new))
            else:
                done.add((old, new))
                joined = '\n'.join(src)
                q = "'%s'" % old
                if joined.count(q) != 1:
                    bad += 1
                    print('NOT RE-PINNED %s %s: %r occurs %d times' % (path, name, old, joined.count(q)))
                    continue
                src = joined.replace(q, "'%s'" % new).split('\n')
                print('%s %s: %r -> %r (the list\'s first element)' % (path, name, old, new))
        if write:
            new_text = '\n'.join(src)
            if new_text != text:
                open(full, 'w', encoding='utf-8').write(new_text)
    print('repin: %s, %d not re-pinned' % ('written' if write else 'dry run', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
