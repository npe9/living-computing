#!/usr/bin/env python3
"""The client's side of QUIXOTE's socket protocol, as a peer of the loopback
(ref/pimm/fep_socket.py).  OURS, after two HELD clients of IFS No.11's
archive: src/QF/qshell/lib/qio.c send_command and src/QF/emacs/comm.el
qxt-send-command, qxt-filter (the same exchange), against the server's
src/QS/server/qifServer.kl1.

    S: +OK Greeting             C: USER name
    S: +OK Welcome ...          C: CMD
    S: +OK Enter term ...       C: a term
    S: +OK Executing...         S: +OK ... Result is:   S: the result term
    (the next CMD, or)          C: QUIT                 S: +OK GOOD BYE

Lines end in a newline; text is EUC.  show_answer() writes a result_query as
Qmacs shows it (src/QF/emacs/databases.el qxt-result-query,
qxt-display-answer; the terms as parse.el's printer writes them)."""
import re

import fep_socket


class Client(fep_socket.Peer):
    """commands: (label, the term's text); log: (label, the result's text)"""

    def __init__(self, user, commands):
        self.user, self.todo = user, list(commands)
        self.heard, self.state, self.log, self.now = b'', 'greeting', [], None
        self.wire = []                  # ('S' or 'C', a line) in order

    def say(self, text):
        self.wire.append(('C', text))
        return (text + '\n').encode('euc_jp')

    def received(self, data):
        self.heard += data
        out = b''
        while b'\n' in self.heard:
            line, self.heard = self.heard.split(b'\n', 1)
            out += self.line(line.decode('euc_jp', 'backslashreplace'))
        return out

    def next(self):
        if not self.todo:
            self.state = 'bye'
            return self.say('QUIT')
        self.now, self.state = self.todo.pop(0), 'cmd'
        return self.say('CMD')

    def line(self, line):
        self.wire.append(('S', line))
        st = self.state
        if st == 'result':
            self.log.append((self.now[0], line))
            return self.next()
        if not line.startswith('+OK'):
            # the server's refusal of a command (-ERR ...) is its answer
            self.log.append((self.now[0] if self.now else st, line))
            return self.next()
        if st == 'greeting':
            self.state = 'welcome'
            return self.say('USER ' + self.user)
        if st == 'welcome':
            return self.next()
        if st == 'cmd':
            self.state = 'executing'
            return self.say(self.now[1])
        if st == 'executing':
            self.state = 'done'
        elif st == 'done':
            self.state = 'result'
        elif st == 'bye':
            self.state = 'end'
        else:
            raise ValueError('client in state %s: %r' % (st, line))
        return b''


# -- terms ---------------------------------------------------------------------

TOKEN = re.compile(r"""\s*(?:("(?:[^"]|"")*")|('(?:[^']|'')*')|([\[\]{}(),|])|(-?\d+)|([^\s\[\]{}(),|"']+))""")


class Text(str):
    """a string, as against an atom"""


def parse(text):
    """a KL1 term as Python: a vector or functor a tuple, a list a list, a
    string a Text, an atom a str, an integer an int"""
    toks, at = [], 0
    text = text.rstrip()
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise ValueError('term: %r' % text[at:at + 40])
        toks.append(m.groups())
        at = m.end()
    pos = 0

    def punct(c):
        return pos < len(toks) and toks[pos][2] == c

    def args(end):
        nonlocal pos
        out = []
        while not punct(end):
            out.append(term())
            if punct(','):
                pos += 1
            elif not punct(end):
                raise ValueError('term: %r' % (toks[pos:pos + 5],))
        pos += 1
        return out

    def term():
        nonlocal pos
        s, q, p, i, a = toks[pos]
        pos += 1
        if s is not None:
            return Text(s[1:-1].replace('""', '"'))
        if i is not None:
            return int(i)
        if p == '[':
            return args(']')
        if p == '{':
            return tuple(args('}'))
        if p is not None:
            raise ValueError('term: unexpected %r' % p)
        name = a if q is None else q[1:-1].replace("''", "'")
        if punct('('):
            pos += 1
            return (name,) + tuple(args(')'))
        return name
    out = term()
    if pos != len(toks):
        raise ValueError('term: %r left over' % (toks[pos:pos + 5],))
    return out


# -- a result as Qmacs shows it (misc.el qxt-lisp2qxt) --------------------------

def list_text(items, one=None):
    return ','.join((one or show)(x) for x in items)


def attribute(a):
    _attr, label, op, value = a
    return show(label[1]) + op + show(value)


def constraint(c):
    _id, mid1, v1, op, mid2, v2 = c
    return ''.join(('' if m == '&void' else show(m) + ':') + show(v) + o
                   for m, v, o in ((mid1, v1, op), (mid2, v2, '')))


def show(t):
    """qxt-lisp2qxt-obj, the terms an answer holds; another is refused"""
    k = t[0]
    if k == 'c_o_term':
        return (str(t[1]) + ('[%s]' % list_text(t[2], attribute) if t[2] else '')
                + ('/[%s]' % list_text(t[3], constraint) if t[3] else ''))
    if k == 'var':
        return str(t[2])
    if k == 'dot':
        return show(t[1]) + '.' + show(t[2][1])
    if k == 'dot_cnstr':
        return ('' if t[1] == '&void' else show(t[1]) + ':') + '%s %s %s' % (show(t[2]), t[3], show(t[4]))
    if k == 'var_cnstr':
        return '%s %s %s' % (show(t[1]), t[2], show(t[3]))
    if k == 'set':
        return '{%s}' % list_text(t[1])
    if k == 'm_id':
        return show(t[1])
    if k in ('string', 'integer', 'exp_name'):
        return '"%s"' % t[1] if k == 'string' else str(t[1])
    if k == 'normal':
        return '[%s]' % list_text(t[1])
    raise ValueError('quixote_client.show: %r' % (t,))


def show_answer(result):
    """the lines Qmacs inserts for a result_query"""
    if result[0] != 'result_query' or result[1] != 'normal':
        return ['** runtime error ** %r' % (result[1:],)]
    out = []
    for n, (_e, dots, variables, _rules) in enumerate(result[2][1], 1):
        out.append('** Answer %d **' % n)
        if dots:
            out.append('IF ' + ', '.join(map(show, dots)) + (' THEN' if variables else ' THEN YES'))
        elif not variables:
            out.append('YES')
        out += map(show, variables)
    return out or ['NO']


def printed(text):
    """[[the words of a printed answer], ..]: the lines of `%%` comments after
    each query of a sample file, without their notes and its counts"""
    out, on = [], False
    for line in text.splitlines():
        if line.startswith('?-'):
            out.append([])
            on = True
        on = on and bool(line.strip())  # a blank line ends the answer
        m = re.match(r'%%(\s.*|\*\* Answer.*)$', line)
        if on and m:
            words = m.group(1).split('\t\t')[0].split()
            if words[:2] == ['**', 'Answer'] or (out[-1] and words[0] != '**'):
                out[-1].append(' '.join(words))
    return out
