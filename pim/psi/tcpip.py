#!/usr/bin/env python3
"""SIMPOS's TCP/IP system on kl0 (docs/simpos/tcpip.md, 2026-12-27).  OURS:
the installation, the driver's model and the runs.  The classes are ESP
stand-ins of their own directory, psi/standin_tcpip/, added only to a PSI
that has TCP/IP (install below); every other PSI is as before, its
`:is_installed(#tcpip_network_subsystem)` failing.  The sockets are the
host's, on 127.0.0.1 (psi/tcpnet.py).

    python3 -I psi/tcpip_demos.py [NAME ...] [--png DIR]
        the demonstrations

The PSI's files: >sys>tcpip>net_config.dat, the HELD file of GRAPE's
install/ directory (IFS No. 29, read from the archive, never copied here),
and >sys>tcpip>host.dat (its form OURS).
"""
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import simpos_fs as FS  # noqa: E402
import simpos_tools  # noqa: E402
import tcpnet  # noqa: E402

STANDIN = os.path.join(HERE, 'standin_tcpip')
DIR = '>sys>tcpip'                              # HELD: net_config.dat:4, e-network.tex
DRIVER = 'simpos##tcpip_driver'
# names HELD (e-network.tex, net_config.dat's icpsi123); numbers OURS (RFC
# 5737's, no real machine's)
HOSTS = {'icpsi108': '192.0.2.108', 'icpsi123': '192.0.2.123', 'icpsi248': '192.0.2.248', 'vax': '192.0.2.1'}

MAIL_TIME = None        # a test's clock, seconds
NEWLINE = 0x0a          # the file system's (psi/tutorial.py file_codes)

_COMPILED = {}


def standins():
    """the classes of psi/standin/, compiled once a process"""
    if 'base' not in _COMPILED:
        _COMPILED['base'] = espc.standins()
    return _COMPILED['base']


def classes():
    """the classes of psi/standin_tcpip/"""
    if 'tcpip' not in _COMPILED:
        out = []
        for f in sorted(os.listdir(STANDIN)):
            if f.endswith('.esp'):
                with open(os.path.join(STANDIN, f), encoding='utf-8') as h:
                    ts, failed = espc.compile_text(h.read(), 'simpos', path=f)
                if failed:
                    raise espc.CompileRefusal('stand-in', '%s: %s' % (f, failed))
                espc.check_standin_refusals(ts, f)
                for t in ts:
                    t.standin = True
                out += ts
        _COMPILED['tcpip'] = out
    return _COMPILED['tcpip']


def held_config():
    """net_config.dat as GRAPE carries it (HELD-SOURCE)"""
    import fuzclust
    return fuzclust.text('fuzclust/install/net_config.dat')


def config(*lines):
    """the held file with LINES more in `@@process` (as e-network.tex has the
    user add one)"""
    text, at = held_config(), '        2000,spawn;\n'
    if text.count(at) != 1:
        raise RuntimeError('net_config.dat has no one %r' % at)
    return text.replace(at, at + ''.join('        %s\n' % x for x in lines))


def host_dat(hosts):
    return '@host\n    @@address\n' + ''.join('        %s,%s;\n' % h for h in sorted(hosts.items()))


# -- the driver's model -------------------------------------------------------

def octets(s, start=0, end=None):
    """a string's elements as bytes: 8-bit ones one each, 16-bit ones two,
    32-bit ones four (pimfep##remote_stream's buffer, @20f).  A held 8-bit
    constant is kept by kl0 as its text, whose codes are JIS's"""
    if s.type == 8:
        return bytes(c if c < 256 else ord(K._encode([c])) for c in s.codes()[start:end])
    codes = s.codes()[start:end]
    w = s.type // 8
    return b''.join((c & ((1 << s.type) - 1)).to_bytes(w, 'big') for c in codes)


def string8(b):
    s = K.Str('', 8)
    s.set_codes(list(b))
    return s


def text8(s):
    """a 16-bit string in the bytes of the net: ASCII, and JIS's two-byte
    characters between its escapes (INFERENCE: ISO-2022-JP, as the held files'
    own archives)"""
    out, kanji = bytearray(), False
    for c in s.codes():
        t = '\n' if c == NEWLINE else K._encode([c])
        if len(t) == 1 and kanji:
            out += b'\x1b(B'
        elif len(t) != 1 and not kanji:
            out += b'\x1b$B'
        kanji = len(t) != 1
        out += (c & 0x7f7f).to_bytes(2, 'big') if kanji else t.encode('ascii', 'replace')
    return bytes(out) + (b'\x1b(B' if kanji else b'')


def text16(b):
    codes, raw, i, kanji = [], bytes(b), 0, False
    while i < len(raw):
        esc = raw[i:i + 3]
        if esc in (b'\x1b$B', b'\x1b$@', b'\x1b(B', b'\x1b(J'):
            kanji, i = esc[1:2] == b'$', i + 3
        elif raw[i] == NEWLINE:
            codes.append(NEWLINE)
            kanji, i = False, i + 1
        elif kanji and i + 1 < len(raw):
            codes.append(raw[i] << 8 | raw[i + 1])
            i += 2
        else:
            codes += K._decode(chr(raw[i]) if raw[i] < 127 else '?')
            i += 1
    s = K.Str('')
    s.set_codes(codes)
    return s


def texts():
    """the operations on text, which need no socket: {name: function of the
    request's arguments}"""
    def reply(line):
        t = line.text
        n = int(t[:3]) if t[:3].isdigit() else 0
        return K.Vec([n, K.Atom('yes' if n and t[3:4] != '-' else 'no')])

    def command(line):
        c, _, rest = line.text.partition(' ')
        return K.Vec([K.Atom(c.upper()), K.Str(rest.strip())])

    def encode(s, type_):
        if type_.name == 'image':
            return string8(octets(s))
        return string8(text8(s).replace(b'\n', b'\r\n'))

    def decode(b, type_):
        raw = octets(b)
        if type_.name == 'image':
            s = K.Str('')
            s.set_codes([int.from_bytes(raw[i:i + 2].ljust(2, b'\0'), 'big') for i in range(0, len(raw), 2)])
            return s
        return text16(raw.replace(b'\r\n', b'\n'))

    def port(s):
        n = [int(x) for x in s.text.split(',')]
        return string8(tcpnet.address('.'.join(map(str, n[:4])), n[4] << 8 | n[5]))

    # Sun RPC (RFC 1057) and its XDR (RFC 1014)
    def word(raw, p):
        if len(raw) < p + 4:
            raise ValueError
        return int.from_bytes(raw[p:p + 4], 'big')

    def xdr_int(b, p):
        n = word(octets(b), p)
        return K.Vec([n - (1 << 32) if n >> 31 else n, p + 4])

    def xdr_string(b, p):
        raw = octets(b)
        n = word(raw, p)
        if len(raw) < p + 4 + n:
            raise ValueError
        return K.Vec([text16(raw[p + 4:p + 4 + n]), p + 4 + (n + 3) // 4 * 4])

    def to_xdr_string(s):
        raw = text8(s)
        return string8(len(raw).to_bytes(4, 'big') + raw.ljust((len(raw) + 3) // 4 * 4, b'\0'))

    def rpc_call(b):
        """{Xid, RPC version, program, version, procedure, where its arguments start}"""
        raw = octets(b)
        if word(raw, 4) != 0:                       # a reply
            raise ValueError
        p = 24
        for _ in range(2):                          # the caller's credentials, and their proof
            p += 8 + (word(raw, p + 4) + 3) // 4 * 4
        return K.Vec([w - (1 << 32) if w >> 31 else w for w in (word(raw, i) for i in (0, 8, 12, 16, 20))] + [p])

    def words(*ns):
        return b''.join((n & 0xffffffff).to_bytes(4, 'big') for n in ns)

    def record(raw):
        return string8(words(1 << 31 | len(raw)) + raw)

    def rpc_datagram(xid, status, body):
        return string8(words(xid, 1, 0, 0, 0, status) + octets(body))

    def split(codes, at):
        out = [[]]
        for c in codes:
            out.append([]) if c == at else out[-1].append(c)
        return out

    # mail (RFC 821, RFC 822)
    def lines_of(s):
        out = split(s.codes(), NEWLINE)
        if not out[-1]:
            out.pop()
        return [of(c) for c in out]

    def of(codes):
        s = K.Str('')
        s.set_codes(codes)
        return s

    def join_lines(ls):
        return of([c for x in ls for c in K.deref(x).codes() + [NEWLINE]])

    def mail(sender, to, subject, ls):
        names = [K.deref(x).text for x in FB.walk(to)]
        head = ['Date: ' + time.strftime('%d %b %y %H:%M:%S GMT', time.gmtime(MAIL_TIME or time.time())),
                'From: ' + sender.text, 'To: ' + ', '.join(n for n in names if n), 'Subject: ' + subject.text, '']
        return join_lines([K.Str(h) for h in head] + FB.walk(ls))

    def opened(e):
        ls = lines_of(e)
        user, _, node = ls[1].text.partition('@')
        return K.Vec([ls[0], K.Str(user), K.Str(node), join_lines(ls[2:])])

    def mail_head(s):
        h = {}
        for x in lines_of(s):
            k, colon, v = x.text.partition(':')
            if not colon:
                break
            h.setdefault(k.lower(), v.strip())
        return K.Vec([K.Str(h.get('from', '')), K.Str(h.get('subject', ''))])

    def mail_data(s):
        raw = b''.join((b'.' if x[:1] == b'.' else b'') + x + b'\r\n' for x in map(text8, lines_of(s)))
        return string8(raw + b'.\r\n')

    def path_of(word, a):
        """RFC 821's `FROM:<...>`, a source route's machines left out"""
        got = re.fullmatch(word.text + r':\s*<(?:[^>:]*:)?([^<>\s]*)>.*', a.text, re.I)
        if not got:
            raise ValueError
        return K.Str(got[1])

    def numbers(letter, names):
        got = [re.fullmatch(re.escape(letter.text) + r'(\d+)', K.deref(n).text) for n in FB.walk(names)]
        return listed([K.Str(str(n)) for n in sorted(int(g[1]) for g in got if g)])

    def telnet(rest, b, n):
        """RFC 854: the data, a line's CR LF as CR (HELD: remote_pimfep_
        executor $or$14/6 @465 looks for 0d alone), the option commands, and
        what is cut short"""
        held, raw = octets(rest), octets(b)[:n]
        if held == b'\r':                           # its CR was given: the LF or NUL after it
            held, raw = b'', raw[1:] if raw[:1] in (b'\n', b'\0') else raw
        raw, data, cmds, i = held + raw, bytearray(), [], 0
        while i < len(raw):
            c = raw[i:i + 3]
            if c[0] != 255:
                data.append(c[0])
                i += 1
            elif len(c) < 2 or c[1] in VERBS and len(c) < 3:
                break
            elif c[1] in VERBS:
                cmds.append(K.Vec([K.Atom(VERBS[c[1]]), c[2]]))
                i += 3
            elif c[1] == 250:                       # a subnegotiation: none was agreed
                end = raw.find(b'\xff\xf0', i)
                if end < 0:
                    break
                i = end + 2
            else:
                if c[1] == 255:
                    data.append(255)
                i += 2
        rest = raw[i:] or (b'\r' if data[-1:] == b'\r' else b'')
        data = data.replace(b'\r\n', b'\r').replace(b'\r\0', b'\r')
        return K.Vec([string8(data), listed(cmds), string8(rest)])

    def telnet_data(b):
        raw = octets(b).replace(b'\xff', b'\xff\xff')
        return string8(re.sub(b'\r(?!\n)', b'\r\n', raw))

    def terminal(b):
        """what a plain terminal shows of it, line by line; the last is still open"""
        raw = octets(b).replace(b'\r', b'\n')
        return listed([text16(x) for x in bytes(c for c in raw if c >= 32 or c in b'\n\x1b').split(b'\n')])
    return dict(
        xdr_int=xdr_int, to_xdr_int=lambda n: string8(words(n)), xdr_string=xdr_string, to_xdr_string=to_xdr_string,
        rpc_call=rpc_call, rpc_datagram=rpc_datagram,
        rpc_reply=lambda *a: record(octets(rpc_datagram(*a))),
        rpc_denied=lambda xid: record(words(xid, 1, 1, 0, 2, 2)),
        split_lines=lambda s: listed(lines_of(s)), join_lines=lambda t: join_lines(FB.walk(t)), mail=mail,
        envelope=lambda f, t, s: join_lines([f, t] + lines_of(s)), opened=opened, mail_head=mail_head,
        mail_data=mail_data, address=path_of, numbers=numbers,
        after_last=lambda t: K.Str(str(max([int(K.deref(n).text) for n in FB.walk(t)] + [0]) + 1)),
        typed=lambda s: string8(b'\r\n'.join(text8(of(part)) for part in split(s.codes(), 13))),
        telnet=telnet, terminal=terminal, telnet_data=telnet_data,
        line=lambda s: string8(text8(s) + b'\r\n'), to_ascii=lambda s: string8(text8(s)),
        from_ascii=lambda b: text16(octets(b)), reply=reply, command=command, encode=encode, decode=decode,
        lines=lambda b: listed([text16(x) for x in octets(b).splitlines()]), port=port,
        unlines=lambda t: string8(b''.join(text8(K.deref(s)) + b'\r\n' for s in FB.walk(t))),
        quoted=lambda s: K.Str('"%s"' % s.text.replace('"', '""')))


def listed(xs):
    t = K.NIL
    for x in reversed(xs):
        t = K.Cons(x, t)
    return t




# -- ROAM (TR-283 App. 2, PRINTED: the fields and the tags; docs/simpos/printed/
# listings/tr0283_p20.esp).  OURS: 16-bit tags, 32-bit integers and lengths, the
# high byte first; the string tag's digits, printed X'0*0#' and not explained:
# # the element type as kl0 has it (3: 8 bits, 4: 16, 5: 32), the long form always
UNDEFINED, INTEGER, ATOM, STRING, HEAP, LIST, STACK = 0xffff, 0x0010, 0x0030, 0x0f00, 0x0f60, 0x0070, 0x0f80
CLASS, EXPORTED, IMPORTED = 0xff10, 0xff20, 0xff30
REQUEST, REPLY = 0x0010, 0x0020
WIDTH = {8: 3, 16: 4, 32: 5}


class Roam:
    """The global objects of a PSI: `exports` {goid: original}, `imports`
    {goid: proxy}"""

    def __init__(self, m, node):
        self.m, self.node, self.exports, self.imports = m, node, {}, {}

    def export(self, obj):
        """the object's identifier, given at its first export (TR-283 p6)"""
        m = self.m
        goid = K.deref(m.get_slot(obj, 'goid'))
        if not isinstance(goid, K.Str):
            n = len(self.exports) + 1
            proc = m.running_process()
            num = K.deref(m.get_slot(proc, 'number')) if isinstance(proc, K.Instance) and 'number' in slots(m, proc) else 0
            goid = K.Str('N%sT%dP%s' % (self.node, n, num if isinstance(num, int) else 0))
            m.set_slot(obj, 'goid', goid)
            m.set_slot(obj, 'x_id', n)
            self.exports[goid.text] = obj
        return goid.text

    def imported(self, cid, goid):
        """the object of an identifier: the original, or a proxy of the same
        class (TR-283 p5: a class's complete name is the same on both)"""
        obj = self.exports.get(goid) or self.imports.get(goid)
        if obj is None:
            if cid not in self.m.lib.templates:
                raise ValueError(cid)
            obj = K.new_instance(self.m.lib, cid, self.m)
            for k, v in (('object_category', K.Atom('proxy')), ('goid', K.Str(goid)), ('x_id', 0)):
                self.m.set_slot(obj, k, v)
            self.imports[goid] = obj
        return obj

    def pack(self, t):
        t = K.deref(t)

        def w(tag, body=b''):
            return tag.to_bytes(2, 'big') + body

        def n4(n):
            return (n & 0xffffffff).to_bytes(4, 'big')
        if isinstance(t, K.Var):
            return w(UNDEFINED)
        if isinstance(t, int):
            return w(INTEGER, n4(t))
        if isinstance(t, K.Atom):
            return w(ATOM, self.pack(K.Str(t.name)))
        if isinstance(t, K.Str):
            codes = t.codes()
            return w(STRING | WIDTH[t.type], n4(len(codes)) + b''.join(
                (c & ((1 << t.type) - 1)).to_bytes(t.type // 8, 'big') for c in codes))
        if isinstance(t, K.Cons):
            return w(LIST, self.pack(t.args[0]) + self.pack(t.args[1]))
        if isinstance(t, K.Vec):
            return w(STACK, n4(len(t.args)) + b''.join(self.pack(x) for x in t.args))
        if isinstance(t, K.ClassRef):
            return w(CLASS, self.pack(K.Str(t.cid)))
        if isinstance(t, K.Instance) and 'object_category' in slots(self.m, t):
            proxy = K.deref(self.m.get_slot(t, 'object_category')) == K.Atom('proxy')
            goid = K.deref(self.m.get_slot(t, 'goid')).text if proxy else self.export(t)
            return w(IMPORTED if proxy else EXPORTED, self.pack(K.Str(t.cid)) + self.pack(K.Str(goid)))
        raise ValueError(repr(t))               # not a global object

    def unpack(self, raw, p=0):
        """-> (term, the place after it)"""
        def n4(at):
            if len(raw) < at + 4:
                raise ValueError
            return int.from_bytes(raw[at:at + 4], 'big')
        tag, p = int.from_bytes(raw[p:p + 2], 'big'), p + 2
        if tag == UNDEFINED:
            return K.Var(), p
        if tag == INTEGER:
            n = n4(p)
            return n - (1 << 32) if n >> 31 else n, p + 4
        if tag == ATOM:
            s, p = self.unpack(raw, p)
            return K.NIL if s.text == K.NIL.name else K.Atom(s.text), p
        if tag & 0xfff0 == STRING:
            bits = {v: k for k, v in WIDTH.items()}[tag & 15]
            n, k = n4(p), bits // 8
            end = p + 4 + n * k
            if len(raw) < end:
                raise ValueError
            s = K.Str('', bits)
            s.set_codes([int.from_bytes(raw[i:i + k], 'big') for i in range(p + 4, end, k)])
            return s, end
        if tag == LIST:
            a, p = self.unpack(raw, p)
            d, p = self.unpack(raw, p)
            return K.Cons(a, d), p
        if tag in (STACK, HEAP):
            n, p, out = n4(p), p + 4, []
            for _ in range(n):
                x, p = self.unpack(raw, p)
                out.append(x)
            return K.Vec(out), p
        if tag == CLASS:
            s, p = self.unpack(raw, p)
            if s.text not in self.m.lib.templates:
                raise ValueError(s.text)
            return K.ClassRef(s.text), p
        if tag in (EXPORTED, IMPORTED):
            c, p = self.unpack(raw, p)
            g, p = self.unpack(raw, p)
            return self.imported(c.text, g.text), p
        raise ValueError(hex(tag))

    # the messages: control field (type, identifier), standard field; no
    # extra field is sent
    def op(self, op, a):
        if op == 'roam_export':
            self.export(a[0])
            return K.Atom('nil')
        if op == 'roam_node':
            return K.Str(re.fullmatch(r'N(.*)T\d+P\d+', a[0].text)[1])
        if op == 'roam_id':
            return K.Str('N%sT%dP%d' % (a[0].text, a[1], a[2]))
        if op == 'pack':
            return string8(self.pack(a[0]))
        if op == 'unpack':
            return self.unpack(octets(a[0]))[0]
        if op == 'roam_request':
            kind, head = REQUEST, [a[0], a[1], a[2]]
        elif op == 'roam_reply':
            kind, head = REPLY, [a[0], a[1]]
        else:
            raw = octets(a[0])
            kind, p, out = int.from_bytes(raw[:2], 'big'), 2, []
            while p < len(raw):
                t, p = self.unpack(raw, p)
                out.append(t)
            n = {REQUEST: 3, REPLY: 2}[kind]
            if out[n] != len(out) - n - 1:              # the arity
                raise ValueError
            return K.Vec([K.Atom('request' if kind == REQUEST else 'reply')] + out[:n] + [K.Vec(out[n + 1:])])
        args = K.deref(a[-1])
        args = args.args if isinstance(args, K.Vec) else []         # `{}` is an atom
        return string8(kind.to_bytes(2, 'big') + b''.join(self.pack(t) for t in head + [len(args)] + list(args)))


def returned(m, new, old):
    """what came back unified with the caller's arguments (TR-283 p7).  KL0
    unifies two strings only when they are one stored string (TM-388 PDF p79):
    here a string is the same when its elements are, and one the method wrote
    in is given its new elements (OURS)"""
    new, old = K.deref(new), K.deref(old)
    if isinstance(new, K.Str) and isinstance(old, K.Str):
        if (new.type, len(new.codes())) != (old.type, len(old.codes())):
            return False
        if new.codes() != old.codes():
            old.set_slice(0, new.codes())
        return True
    if type(new) is type(old) and isinstance(new, (K.Cons, K.Vec)):
        return len(new.args) == len(old.args) and all(returned(m, x, y) for x, y in zip(new.args, old.args))
    return m.unify(new, old)


def slots(m, obj):
    return {s.name for s in m.lib.build(obj.cid).instance_slots}


ROAM = ('roam_export', 'roam_node', 'roam_id', 'pack', 'unpack', 'roam_request', 'roam_reply', 'roam_message')


# -- pathnames with a node (`icpsi248::>sys>user>cgs`), sent to net_files -------
FILES = 'simpos##net_files'


def node_of(m, path):
    """(node, local part) of a pathname string; None when it has no node, or
    this PSI's"""
    path = K.deref(path)
    if isinstance(path, K.Str) and '::' in path.text:
        node, _, local = path.text.partition('::')
        mine = m.get_slot(K.ClassRef('simpos##network_node_name'), 'my_node').text
        return (node, local) if node != mine else ('', local)
    return None


def on_paths(m, key, *places):
    """method KEY's pathnames are at PLACES (its arguments).  With one on
    another node the send goes to the class net_files; this PSI's own name is
    taken off"""
    old, (_cid, _sec, name, arity) = m.models[key], key

    def model(m):
        far = False
        for i in places:
            t = K.deref(m.x[i])
            if name == 'copy' and isinstance(t, K.Cons) and K.deref(t.args[1]) == K.NIL:
                t = m.x[i] = K.deref(t.args[0])         # gog CGS_INSTALLER.esp:211 `[FROM],[TO]`
            at = node_of(m, t)
            if at and not at[0]:
                m.x[i] = K.Str(at[1])
            far = far or bool(at and at[0])
        if not far:
            return old(m)
        m.x[arity - 1] = K.ClassRef(FILES)
        return m.dispatch(m.x[arity - 1], name, arity)
    m.models[key] = model


def remote_or_local(old):
    """:remote_or_local(#pathname, Path, ^Node, ^Local, ^Full, ^Kind) for a
    pathname with a node.  INFERENCE: `remote_node` HELD (celplace parser.esp,
    psi/simpos_files.py remote_or_local; kappa2 RITRAPP.ESP:27)"""
    def model(m):
        at = node_of(m, m.x[0])
        if at is None:
            return old(m)
        if not at[0]:
            m.x[0] = K.Str(at[1])
            return old(m)
        got = (m.unify(m.x[1], K.Str(at[0])) and m.unify(m.x[2], K.Str(at[1])) and m.unify(m.x[3], K.deref(m.x[0]))
               and m.unify(m.x[4], K.Atom('remote_node')))
        return m.proceed() if got else m.fail()
    return model


def install_paths(m):
    D, C, P = 'simpos##directory', 'class', ('simpos##pathname', 'class', 'remote_or_local', 6)
    import kwic_esp
    m.models.setdefault((D, C, 'retrieve_with_wildcard', 3), kwic_esp.retrieve_with_wildcard3)
    for name, n in (('retrieve', 3), ('retrieve', 4), ('retrieve_with_wildcard', 3), ('retrieve_with_wildcard', 4),
                    ('delete', 3), ('delete', 4), ('make', 4)):
        on_paths(m, (D, C, name, n), 1)
    on_paths(m, ('simpos##file_utility', C, 'copy', 3), 0, 1)
    m.models[P] = remote_or_local(m.models[P])


VERBS = {251: 'will', 252: 'wont', 253: 'do', 254: 'dont'}       # RFC 854
TEXTS = texts()


def driver(m):
    """:do(#tcpip_driver, Request, Reply): Reply {Status, Value}"""
    net = m.tcpnet
    q = K.deref(m.x[0])
    a = [K.deref(x) for x in q.args]
    op, a = a[0].name, a[1:]
    nil = K.Atom('nil')
    if op == 'roam_unify':
        got = 'normal' if returned(m, a[0], a[1]) else 'different', nil
    elif op in ROAM:
        try:
            got = 'normal', m.roam.op(op, a)
        except (ValueError, IndexError, KeyError):
            got = 'invalid', nil
    elif op in TEXTS:
        try:
            got = 'normal', TEXTS[op](*a)
        except (ValueError, IndexError):
            got = 'invalid', nil
    elif op == 'named':
        got = ('normal', K.ClassRef(a[0].text)) if a[0].text in m.lib.templates else ('unknown', nil)
    elif op == 'initiable':
        got = 'normal' if m.lib.send(m.lib.build(a[0].cid), 'class', 'initiate', 1) else 'unknown', nil
    elif op == 'join':
        data, s, w = octets(a[0]), a[1], a[2] // 8
        new = [int.from_bytes(data[i:i + w], 'big') for i in range(0, len(data), w)]
        old = s.codes()
        s.set_codes((new + old[len(new):])[:len(old)])
        got = 'normal', nil
    elif op == 'wait':
        net.wait(a[0], a[1].name, a[2], a[3], *[K.resolve(x) for x in a[4:]])
        got = 'normal', nil
    elif op == 'send':
        # SIZE elements in all, FROM the first; the answer in elements
        w = a[1].type // 8
        st, n = net.run('send', a[0], octets(a[1], a[2], a[3]))
        while st == 'normal' and n % w:         # half an element: the rest of it now
            st2, more = net.run('send', a[0], octets(a[1], a[2], a[3])[n:n + w - n % w])
            st, n = (st, n + more) if st2 == 'normal' else (st if st2 == 'would_block' else st2, n)
        got = st, n // w if st == 'normal' else nil
    elif op == 'receive':
        s = a[1]
        w = s.type // 8
        st, data = net.run('receive', a[0], len(s.codes()) * w)
        if st == 'normal':
            while len(data) % w:                # the rest of an element is on its way
                st2, more = net.run('receive', a[0], w - len(data) % w)
                data += more or b''
                if st2 == 'normal' and not more:
                    data += b'\0'
            new = list(data) if w == 1 else [int.from_bytes(data[i:i + w], 'big') for i in range(0, len(data), w)]
            s.set_codes(new + s.codes()[len(new):])
            got = st, len(new)
        else:
            got = st, nil
    elif op == 'alarm':
        net.wait(0, 'time', a[0], a[1])
        got = 'normal', nil
    elif op == 'receive_datagram':
        st, v = net.run('receive_from', a[0])
        got = st, K.Vec([string8(v[1]), string8(v[0])]) if st == 'normal' else nil
    elif op == 'send_datagram':
        got = net.run('send_to', a[0], octets(a[2]), octets(a[1]))[0], nil
    elif op == 'send_to':
        name = a[1].text.encode()
        st, _ = net.run('send_to', a[0], bytes([len(name)]) + name + octets(a[2]), octets(a[3]))
        got = st, nil
    elif op == 'receive_from':
        st, v = net.run('receive_from', a[0])
        if st == 'normal':
            data, n = v[0], v[0][0]
            got = st, K.Vec([K.Str(data[1:n + 1].decode()), string8(data[n + 1:]), len(data) - n - 1])
        else:
            got = st, nil
    else:
        st, v = net.run(op, *[x.name if isinstance(x, K.Atom) else octets(x) if isinstance(x, K.Str) else x for x in a])
        if isinstance(v, tuple):
            v = K.Vec([v[0], string8(v[1])])
        elif isinstance(v, bytes):
            v = string8(v)
        elif isinstance(v, str):
            v = K.Str(v)
        got = st, nil if v is None else v
    return m.proceed() if m.unify(m.x[1], K.Vec([K.Atom(got[0]), got[1]])) else m.fail()


def add_class(m, t):
    """template T in the library, in place of the one of its name"""
    if m.lib.templates.pop(t.id, None):
        m.lib.packages[t.package]['classes'].remove(t.id)
    m.lib.add(t)


def install(m, node, net_dir, hosts=None, conf=None, user=''):
    """TCP/IP on machine M, which is NODE of HOSTS {name: IP address}"""
    hosts = dict(hosts or HOSTS)
    for t in classes():
        add_class(m, t)
    m.models = dict(m.models)
    m.models[(DRIVER, 'class', 'do', 3)] = driver
    import cil
    m.models.setdefault(('simpos##directory', 'class', 'make', 4), cil.directory_make4)
    # INFERENCE (its name, and get_atom_string/3 its converse): the atom of a
    # string; HELD-CALLER pimfep##remote_pimfep_executor @26b `status`
    m.models[('simpos##symbolizer', 'class', 'get_atom', 3)] = K.Machine.symbolizer_enter_atom
    for key in [k for k in m.models if k[0] in {t.id for t in classes()} - {DRIVER}]:
        del m.models[key]
    m.lib.str8 = True
    m.roam = Roam(m, node)
    install_paths(m)
    m.tcpnet = tcpnet.Net(net_dir, hosts[node])
    simpos_tools.place(m, DIR, 'net_config.dat', conf or config())
    simpos_tools.place(m, DIR, 'host.dat', host_dat(hosts))
    m.set_slot(K.ClassRef('simpos##network_node_name'), 'my_node', K.Str(node))
    m.set_slot(K.ClassRef('simpos##login_users'), 'console', K.Str(user))
    m.set_slot(K.ClassRef('simpos##net_print'), 'nodes', listed([K.Str(h) for h in hosts if h != node]))
    return m.tcpnet


# -- a PSI --------------------------------------------------------------------

BOOT = '''class tcpip_boot has
nature as_boot_program;
instance
:goal(Prog) :-
    :create(#boot_process, B), :activate(B, Prog),
    :create(#pimfep##simpos_user, "%(user)s", "%(user)s", SU),
    :self(#process, P), :setup_process(SU, P),
    :initiate(#tcpip_network_subsystem),
    %(coordinator)s
    %(programs)s
    :create(#stream, Idle), :get(Idle, _);
end.'''
PROGRAM = ':create(#%s, X%d), :create(#process, P%d), :activate(P%d, X%d),'


WRITES = ('putl', 'putb', 'putf', 'putc', 'show')
WINDOWS = {'simpos##standard_io_window', 'simpos##pmacs_window', 'simpos##messenger'}


class Psi:
    """One PSI on the net of directory NET_DIR.  TEXTS: ESP sources, in
    package PACKAGE; COMPILED: classes already compiled; PROGRAMS: classes started at the boot; SETUP(machine)
    before it; BATCHES: [(when, events)], the user's: given at an idle moment
    when WHEN(psi) is true, or, WHEN a number, when nothing has come for that
    many seconds; events a list, or a function of the psi that may give one.
    It ends when UNTIL(psi) is true at an idle moment with no batch left."""

    def __init__(self, node, net_dir, user='pmpsi', texts=(), programs=(), batches=(), until=None, setup=None,
                 hosts=None, conf=None, package='simpos', compiled=(), max_steps=60000000, limit=15, coordinator=True):
        progs = ''.join(PROGRAM % (p, i, i, i, i) for i, p in enumerate(programs))
        boot = BOOT % dict(user=user, programs=progs, coordinator=':start(#coordinator),' if coordinator else '')
        lib = K.load_six()
        for t in standins():
            lib.add(t)
        m = K.Machine(lib, max_steps=max_steps)
        FS.mount(m, homes=(FS.ME,) if user == FS.USER else (FS.ME, '>sys>user>' + user))
        self.net = install(m, node, net_dir, hosts, conf, user)
        for t in compiled:
            m.lib.add(t)
        for text, pkg in [(t, package) for t in texts] + [(boot, 'simpos')]:
            ts, failed = espc.compile_text(text, pkg)
            bad = [(k[0], k[1], why, str(d)) for t in ts for k, why, d in t.refusals]
            if failed or bad:
                raise RuntimeError('tcpip: a program does not compile: %r %r' % (failed, bad))
            for t in ts:
                m.lib.add(t)
        if user != FS.USER:
            U = K.ClassRef('simpos##user')
            m.reset()
            next(iter(m.solve_send(U, 'register', [K.Str(user), K.Str(user), K.Atom('general'), U])))
        if setup:
            setup(m)
        (self.prog,) = K.call_class_method(m, 'simpos##tcpip_boot', 'create', [K.Var()])[0]
        self.m, self.node, self.batches, self.until, self.limit = m, node, list(batches), until, limit
        self.stop, self.ended, self.over, self.shots = None, False, False, {}
        self.wrote = ''             # what the programs wrote on windows, for the scripts and the tests
        dispatch = m.dispatch

        def seen(recv, name, arity, *a, **kw):
            if name in WRITES and isinstance(recv, (K.Instance, K.ClassRef)) and set(
                    m.lib.build(recv.cid).order) & WINDOWS:
                self.keep(name, [K.deref(m.x[i]) for i in range(arity - 1)])
            return dispatch(recv, name, arity, *a, **kw)
        m.dispatch = seen

    def keep(self, name, args):
        if name == 'putc' and isinstance(args[0], int):
            args = [K.Str(K._encode([args[0]]))]
        t = [text8(x).decode('iso2022_jp') for x in args if isinstance(x, K.Str) and x.type == 16]
        self.wrote += (t[0].replace('\\n', '\n') if t else '') + ('\n' if name == 'putl' else '')

    def idle(self, _m):
        """kl0's idle hook: every process waits"""
        since, end = time.monotonic(), time.monotonic() + self.limit
        while True:
            got = self.net.ready(0.005)
            if got:
                return [(s, K.Atom(e) if isinstance(e, str) else e) for s, e in got]
            now = time.monotonic()
            if self.batches:
                when = self.batches[0][0]
                if when(self) if callable(when) else now - since >= when:
                    events = self.batches.pop(0)[1]
                    if callable(events):
                        events = events(self)
                    if events:
                        s = self.m.get_slot(K.ClassRef('simpos##coordinator'), 'events')
                        return [(s, e if not isinstance(e, list) else FB.event(e)) for e in events]
                    since = now
            elif self.until is None or self.until(self):
                self.ended = True
                return None
            if now > end:
                self.late = True
                return None

    def run(self):
        """boot and run to the end"""
        m = self.m
        m.idle_hook = self.idle
        m.reset()
        try:
            any(True for _ in m.solve_send(self.prog, 'invoke', [self.prog]))
        except (K.Refusal, K.Raised) as e:
            self.stop = e
        finally:
            self.over = True
            self.net.close()
        if not self.ended:
            raise RuntimeError('%s stopped by itself%s: %s at %s' % (
                self.node, ' (nothing came for %d s)' % self.limit if getattr(self, 'late', False) else '',
                self.stop and '%s: %s' % (getattr(self.stop, 'cause', type(self.stop).__name__),
                                          getattr(self.stop, 'detail', self.stop)),
                FB.PsiSide.where(self)))
        return self

    def frame(self):
        import windev
        return windev.device(self.m).frame


def shot(name):
    """a batch that only keeps the screen, as NAME"""
    def take(psi):
        import windev
        psi.shots[name] = windev.png_bytes(psi.frame())
        return []
    return take


def run(*psis):
    """the PSIS together, a thread each; the first error of any is raised"""
    errors = []

    def one(p):
        try:
            p.run()
        except BaseException as e:
            errors.append(e)
            for q in psis:
                q.limit = 0
    old = threading.stack_size(512 * 1024 * 1024)
    try:
        ts = [threading.Thread(target=one, args=(p,), daemon=True) for p in psis]
        for t in ts:
            t.start()
    finally:
        threading.stack_size(old)
    for t in ts:
        t.join()
    if errors:
        raise errors[0]
    return psis


def held_classes(text, package, name):
    """a held file's classes, an item that is not ESP dropped, as every
    application's harness here does (psi/gog_esp.py) -> (templates, dropped)"""
    defs, _ = espc.parse_text(text, name)
    ts, failed = espc.compile_classes(defs, package)
    if failed:
        raise RuntimeError('tcpip: %s: %r' % (name, failed))
    return ts, espc.source_refusals(defs, name)


def value(x):
    x = K.deref(x)
    return x.text if isinstance(x, K.Str) else x.name if isinstance(x, K.Atom) else x


def slot(psi, cls, name):
    return value(psi.m.get_slot(K.ClassRef(cls), name))
