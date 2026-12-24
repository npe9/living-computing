"""sx.py -- the text between the phases.  CHOSEN: one statement or macro to a
line, in parenthesized prefix form; an atom that is not plain is quoted.
Every phase reads its input from this text and nothing else."""
import re

_PLAIN = re.compile(r'[^\s()"]+\Z')
_TOKEN = re.compile(r'\s*(?:([()])|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def dump(x):
    if isinstance(x, (list, tuple)):
        return '(' + ' '.join(dump(y) for y in x) + ')'
    s = str(x)
    if _PLAIN.match(s):
        return s
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def load(line):
    stack, at = [[]], 0
    line = line.rstrip()
    while at < len(line):
        m = _TOKEN.match(line, at)
        if not m:
            raise ValueError('unreadable text: %r' % line[at:at + 40])
        at = m.end()
        if m.group(1) == '(':
            stack.append([])
        elif m.group(1) == ')':
            x = stack.pop()
            stack[-1].append(x)
        elif m.group(2) is not None:
            stack[-1].append(re.sub(r'\\(.)', r'\1', m.group(2)))
        else:
            stack[-1].append(m.group(3))
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError('unbalanced text: %r' % line[:60])
    return stack[0][0]
