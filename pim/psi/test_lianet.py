#!/usr/bin/env python3
"""LIA-net (docs/lia_net.md, 2026-12-27): the NCP stand-ins on kl0, two and
three PSIs on the simulated medium (TCP on 127.0.0.1), Talk, and the lia
login of PIMOS from its tape.

    python3 -I psi/test_lianet.py           (~40 s)
    LIANET_SLIM=SLIM python3 psi/test_lianet.py
        also PIMOS live on ref/native, against the tape

What is checked:
  Table    the manual's nclia.dat lines (HELD form) give the addresses,
           and an address its node and its name
  Net      data both ways through the held callers' interface; the same
           with frames lost, repeated, and all lost (status 903); a message
           of 4096 bytes cut to packets of at most 1400; refusal (902), an
           unknown name (901), a read's time limit (995); a bridge
  Group    1:n: every member reads the message or none does (commitment)
  Datagram delivered to each address; more than 1400 bytes is 906
  Spawn    an unknown program is `invalid_process`, a dead node
           `spawn_server_is_dead`
  Talk     the list, the comment, both windows' texts, sending by word and
           by line, BYE, refusal
  Login    the held lia server and requester; PIMOS's packets from the
           tape; the shell's texts in the window of the user's PSI
  Without  a PSI with no network is as before

Each planted by tools/inject_run.py tools/injections/lianet.json, OBSERVED
(2026-12-27), none missed:
  address_bytes_swapped   all but test_all_lost, test_not_installed
  no_retransmission       test_all_lost, test_group_acks_lost, test_lost
  repeat_not_acknowledged test_group_acks_lost
  no_carried_ack          test_lost
  no_cutting              test_long_message
  refusal_accepted        test_statuses
  timeout_is_zero         test_statuses
  no_commitment           test_group, test_group_none
  one_member_only         test_datagram, test_group, test_group_acks_lost,
                          test_group_none
  long_datagram           test_datagram
  bridge_open             test_bridge
  grant_ignored           test_conversation, test_tape
  unknown_program_started test_spawn
  dead_node_unnoticed     test_spawn
  comment_lost            test_tape
  mode_starts_line        test_conversation
  bye_one_side            test_conversation
  refusal_is_success      test_refused
  words_swapped_32        test_tape
  dead_children_kept      test_tape
  always_installed        test_not_installed
  duplicate_taken         test_group_acks_lost, test_repeated
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import lia  # noqa: E402
import lianet as L  # noqa: E402

STEPS = 6000000
NODES = {'a': (0x89, 0x7C, 1), 'b': (0x89, 0x7D, 1), 'c': (0x89, 0x7E, 1)}
EXTRA = [('a::echo', 0x89, 0x7C, 1, 0x40), ('b::member', 0x89, 0x7D, 1, 0x41), ('c::member', 0x89, 0x7E, 1, 0x41),
         ('all::members', 0x89, 0x7D, 1, 0x41), ('all::members', 0x89, 0x7E, 1, 0x41)]

# a test program: its goal is GOAL, what it saw goes to `log`
PROBE = '''class %s has nature as_program; attribute log := 0;
:note(C, X) :- (C!log == 0, !, :create(#list, N), C!log := N ; true), :add_last(C!log, X);
instance
:goal(P) :- %s;
local
opened(Name, L) :- :create(#network_listener, L, notify, 0), :get_user_profile(#user_process_profile, Name, 1, F, 0),
        :attach_user_profile(L, F, 0);
buffer(B) :- :create(#network_listener_buffer, B, 2048, 16);
read(L, E, G, T, St) :- buffer(B), :submit_read(L, B, R, 0), :wait(L, R, [{_, St} | _]), got(St, B, E, G, T);
got(0, B, E, G, T) :- !, :convert(B, S, N, E, G, 0, 0), value(N / 2, M), text(M, S, T);
got(_, _, none, 0, "");
text(0, _, "") :- !;
text(N, S, T) :- new_string(T, N, 16), substring(S, 0, N, X), set_substring(T, 0, N, X);
write(L, G, T, St) :- filled(T, B), :write_data(L, B, G, R, 0), :wait(L, R, [{_, St} | _]);
filled(T, B) :- string(T, N, _), buffer(B), :data_buffer(B, D), set_substring(D, 0, N, T),
        :set_send_data_size(B, N * 2);
call(L, Name, G, St) :- :connect(L, 0, Name, G, _, St);
end.'''
SERVER = '''opened("a::echo", L), :listen(L, 0), read(L, E1, G, _, 0), :note(#server, E1),
        :consult_group_member(L, G, Ms, _), :consult_network_address(#network_address_table, Ms, [A]),
        :segment_node_address(#network_address_table, A, X, Y, Z),
        :get_node_name(#network_address_table, Node, X, Y, Z), :note(#server, Node),
        read(L, E2, G, T, 0), :note(#server, E2), :note(#server, T),
        :create(#network_listener, L2, notify, 0), :grant_network_group(L, L2, G, 0),
        write(L2, G, "world", S), :note(#server, S), :disconnect(L2, G, 0)'''
CLIENT = '''opened(new, L), call(L, "a::echo", G, S), :note(#client, S), S == 0,
        write(L, G, %s, S1), :note(#client, S1),
        read(L, E, _, T, _), :note(#client, E), :note(#client, T), read(L, E2, _, _, _), :note(#client, E2)'''


def psi(node, cls=None, goal=None, extra=EXTRA, nodes=NODES, **kw):
    return L.Psi(node, nodes, texts=[PROBE % (cls, goal)] if cls else (), program=cls, extra=extra,
                 max_steps=STEPS, **kw)


def value(x):
    x = K.deref(x)
    return x.text if isinstance(x, K.Str) else x.name if isinstance(x, K.Atom) else x


def log(p, cls):
    ls = p.m.get_slot(K.ClassRef('simpos##' + cls), 'log')
    return [value(x) for x in FB.walk(p.m.get_slot(ls, 'elements'))] if isinstance(ls, K.Instance) else []


def pair(client=CLIENT % '"hello"', server=SERVER, nodes=NODES, extra=EXTRA, **kw):
    s, c = psi('a', 'server', server, nodes=nodes, extra=extra), psi('b', 'client', client, nodes=nodes, extra=extra)
    frames = L.run([s, c], **kw)
    return log(s, 'server'), log(c, 'client'), frames


BOTH = (['connected', 'b', 'read_additional_completion', 'hello', 0],
        [0, 0, 'read_additional_completion', 'world', 'disconnected'])


class Table(unittest.TestCase):
    def test_manual_lines(self):
        # the example of pimosman Eman/e-network.tex
        nodes = {'icpsi108': (0x89, 0x7C, 0x01)}
        text = L.table(nodes)
        self.assertIn('icpsi108::spawn0,89,7C,01,00;', text)
        self.assertIn('icpsi108::spawn ,89,7C,01,01;', text)
        p = L.Psi('icpsi108', nodes, mine=L.MYLIA, max_steps=STEPS)
        L.run([p])
        T = 'simpos##network_address_table'

        def ask(name, *a):
            return K.call_class_method(p.m, T, name, list(a))
        for name, a in (('spawn0', 0x897C0100), ('spawn', 0x897C0101), ('pimos_remote_login_server', 0x897C0140)):
            word = a - (1 << 32)
            got = ask('consult_network_address', K.Cons(K.Str('icpsi108::' + name), K.NIL), K.Var())[0][1]
            self.assertEqual([x & 0xffffffff for x in FB.walk(got)], [a])
            self.assertEqual(value(ask('consult_process_name', word, K.Var())[0][1]), 'icpsi108::' + name)
            self.assertEqual(ask('segment_node_address', word, K.Var(), K.Var(), K.Var())[0][1:], [0x89, 0x7C, 1])
        self.assertEqual(value(ask('get_node_name', K.Var(), 0x89, 0x7C, 1)[0][0]), 'icpsi108')
        self.assertEqual(ask('get_node_name', K.Var(), 0x89, 0x7D, 1), [])


class Net(unittest.TestCase):
    def test_both_ways(self):
        s, c, frames = pair()
        self.assertEqual((s, c), BOTH)
        self.assertEqual([f['kind'] for f in frames],
                         ['call', 'accepted', 'data', 'ack', 'data', 'ack', 'disconnect', 'ack'])

    def test_lost(self):
        s, c, frames = pair(fault=lambda n, r: [] if n in (0, 1, 3, 5, 9, 12) else [r])
        self.assertEqual((s, c), BOTH)
        self.assertEqual([f['n'] for f in frames if not f['carried']], [0, 1, 3, 5, 9, 12])

    def test_repeated(self):
        s, c, _f = pair(fault=lambda n, r: [r, r])
        self.assertEqual((s, c), BOTH)

    def test_all_lost(self):
        s, c, frames = pair(fault=lambda n, r: [])
        self.assertEqual((s, c), ([], [903]))
        self.assertEqual([f['clock'] for f in frames], [0, 5, 10, 15, 20, 25])

    def test_long_message(self):
        text = 'abcdefgh' * 256
        s, c, frames = pair(client=CLIENT % ('"%s"' % text))
        self.assertEqual(s[3], text)
        self.assertEqual(c, BOTH[1])
        self.assertEqual([f['size'] for f in frames if f['kind'] == 'data'], [1400, 1400, 1296, 10])

    def test_statuses(self):
        s, c, _f = pair(server='opened("a::echo", L), read(L, E, _, _, _)',
                        client='''opened(new, L), call(L, "a::echo", _, S), :note(#client, S),
        call(L, "a::nobody", _, S2), :note(#client, S2), call(L, "a::77", _, S3), :note(#client, S3),
        :set_waiting_time(L, 1, 0), read(L, _, _, _, S4), :note(#client, S4)''')
        self.assertEqual(c, [902, 901, 902, 995])

    def test_bridge(self):
        nodes = {'a': (0x89, 0x7C, 1), 'b': (0x8A, 0x7D, 1)}
        extra = EXTRA[:1]
        self.assertEqual(pair(nodes=nodes, extra=extra, bridges=[(0x8A, 0x8B), (0x8B, 0x89)])[:2], BOTH)
        self.assertEqual(pair(nodes=nodes, extra=extra)[1], [903])


class Several(unittest.TestCase):
    MEMBER = '''opened("%s::member", L), :listen(L, 0), read(L, E, _, _, _), :note(#member, E),
        read(L, E2, _, T, _), :note(#member, E2), :note(#member, T)'''
    CALLER = '''opened(new, L), call(L, "all::members", G, S), :note(#caller, S), write(L, G, "to all", S2),
        :note(#caller, S2)'''

    def three(self, caller, member, fault=None):
        ps = [psi('a', 'caller', caller), psi('b', 'member', member % 'b'), psi('c', 'member', member % 'c')]
        frames = L.run(ps, fault=fault)
        return log(ps[0], 'caller'), log(ps[1], 'member'), log(ps[2], 'member'), frames

    def test_group(self):
        a, b, c, frames = self.three(self.CALLER, self.MEMBER)
        self.assertEqual(a, [0, 0])
        self.assertEqual((b, c), ((['connected', 'read_additional_completion', 'to all'],) * 2))
        kinds = [f['kind'] for f in frames if f['host'] == 'a' and f['kind'] != 'ack']
        self.assertEqual(kinds, ['call', 'call', 'prepare', 'prepare', 'commit', 'commit'])

    def test_group_none(self):
        # c's answers to prepare are lost: b, which has the message, may not read it
        def fault(n, r):
            f = lia.decode(r)
            return [] if f['kind'] == 'ack' and lia.place(f['frm']) == NODES['c'] else [r]
        a, b, c, frames = self.three(self.CALLER, self.MEMBER, fault)
        self.assertEqual(a, [0, 905])
        self.assertEqual((b, c), (['connected'], ['connected']))
        self.assertIn(('abort', 'b'), [(f['kind'], f['there']) for f in frames])

    def test_group_acks_lost(self):
        # the first acknowledgements are lost: a repeated packet, which
        # nothing else answers, is acknowledged again and read once
        lost = []

        def fault(n, r):
            if lia.decode(r)['kind'] == 'ack' and len(lost) < 4:
                lost.append(n)
                return []
            return [r]
        a, b, c, _f = self.three(self.CALLER, self.MEMBER, fault)
        self.assertEqual((len(lost), a), (4, [0, 0]))
        self.assertEqual((b, c), ((['connected', 'read_additional_completion', 'to all'],) * 2))

    def test_datagram(self):
        a, b, c, frames = self.three('''opened(new, L), filled("one packet", B),
        :write_datagram(L, B, ["b::member", "all::members"], R, 0), :wait(L, R, [{_, S} | _]), :note(#caller, S),
        buffer(B2), :set_send_data_size(B2, 1402), :write_datagram(L, B2, ["b::member"], R2, 0),
        :wait(L, R2, [{_, S2} | _]), :note(#caller, S2)''',
                                     '''opened("%s::member", L), read(L, E, _, T, _), :note(#member, E),
        :note(#member, T), read(L, E2, _, _, _), :note(#member, E2)''')
        self.assertEqual(a, [0, 906])
        self.assertEqual((b, c), (['datagram', 'one packet', 'datagram'], ['datagram', 'one packet']))

    def test_spawn(self):
        a = psi('a', 'caller', ''':spawn(#net_spawn_user, "b", "no_such", _, nil, _, S), :note(#caller, S),
        :spawn(#net_spawn_user, "c", "login_users", _, nil, _, S2), :note(#caller, S2),
        :spawn(#net_spawn_user, "b", 10, _, nil, M, S3), :note(#caller, S3), :note(#caller, M)''')
        L.run([a, psi('b')])
        self.assertEqual(log(a, 'caller'), ['invalid_process', 'spawn_server_is_dead', 'success', 'pmpsi'])


def windows(p):
    """{title: transcript} of the PSI's windows now"""
    m = p.m
    return [value(m.get_slot(w, 'title')) for w in FB.walk(m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))]


def cells(p, x, y, cols, rows):
    import windev
    return [ln.rstrip() for ln in windev.read_cells(p.frame(), x, y, cols, rows)]


class Talk(unittest.TestCase):
    def talk(self, script):
        ps = [L.talk_psi(n, script) for n in L.TALK_NODES]
        return ps, L.run(ps)

    def test_conversation(self):
        seen = {}

        def look(key):
            def f(p):
                seen[key] = (sorted(windows(p)), cells(p, 123, 140, 48, 3), cells(p, 123, 440, 48, 3))
                return []
            return f
        s = L.talk_script()
        s['i3psi7'].insert(-2, (12.5, look('a')))
        s['i3psi009'].append((12.6, look('b')))
        s['i3psi009'].sort(key=lambda x: x[0])
        ps, frames = self.talk(s)
        said, answered = ['hello, is the PIM/m free', 'thank you', ''], ['yes, log in by lia', '', '']
        self.assertEqual(seen['a'][0], ['TALK INPUT     TO i3psi009 :: hiroyuki',
                                        'TALK OUTPUT    FROM i3psi009 :: hiroyuki'])
        self.assertEqual(seen['b'][0], ['TALK INPUT     TO i3psi7 :: reiko', 'TALK OUTPUT    FROM i3psi7 :: reiko'])
        self.assertEqual(seen['a'][1][:2], said[:2])
        self.assertEqual(seen['a'][2], answered)
        self.assertEqual(seen['b'][1][0], answered[0])
        self.assertEqual(seen['b'][2], said)
        # by word at first (TM-401 PDF p9), then, after MODE, by line
        sizes = [f['size'] // 2 for f in frames if f['kind'] == 'data' and f['host'] == 'i3psi7' and f['size'] < 60]
        self.assertEqual(sizes[-6:], [7, 3, 4, 6, 5, 10])
        # BYE: every window of the talk is gone, on both sides
        self.assertEqual([windows(p) for p in ps], [[], []])

    def test_refused(self):
        ps, _f = self.talk(L.talk_script(answer=L.REFUSE, talk=False))
        self.assertEqual(windows(ps[0]), ['TALK     TO i3psi009 :: hiroyuki'])
        self.assertEqual(windows(ps[1]), [])
        w = FB.walk(ps[0].m.get_slot(K.ClassRef('simpos##coordinator'), 'windows'))[0]
        self.assertIn('Refused.', [value(x) for x in FB.walk(ps[0].m.get_slot(w, 'history'))])


SHELL = ['Shell>> cn', 'Current node   = 0', 'Number of node = 1', 'Shell>>']


class Login(unittest.TestCase):
    def check(self, psis):
        fep, user = psis
        self.assertEqual([x[1] for x in user.requester_window() if x[0] == 'put'][:7],
                         ['Enter FEP node name--------->', 'Enter your PIMOS user name-->',
                          'Enter your PIMOS password--->', 'Your request is accepted.', 'Login procedure starts.',
                          'OK. Your initial program starts.<000a>', 'Good luck!<000a>'])
        self.assertIn('PIMOS CONSOLE', windows(user))
        self.assertEqual(windows(fep), [])
        got = cells(user, 203, 220, 20, 4)
        self.assertEqual(got[:3] + [got[3][:7]], SHELL)

    def test_tape(self):
        with open(L.TAPE) as f:
            answer = L.from_tape(json.load(f)['exchanges'])
        psis = L.login_psis(answer)
        L.run(psis)
        self.assertEqual(answer.left, [])
        self.check(psis)
        # the login record: this node, the user's names (fep_services.md §6.5)
        rec = [FB.show(r) for out, _g in psis[0].exchanges for r in out]
        self.assertEqual(sum('icpsi123' in ''.join(chr(b) for b in x[3][13::2]) for x in rec
                             if len(x) > 3 and isinstance(x[3], bytes)), 1)

    @unittest.skipUnless(os.environ.get('LIANET_SLIM'), 'LIANET_SLIM names no slim image')
    def test_live(self):
        tape = []
        pim = L.pimos(os.environ['LIANET_SLIM'])
        psis = L.login_psis(L.answering(pim, tape))
        L.run(psis)
        pim.finish()
        self.check(psis)
        with open(L.TAPE) as f:
            self.assertEqual(tape, json.load(f)['exchanges'])


class Without(unittest.TestCase):
    def test_not_installed(self):
        m = K.Machine(K.load_six(), max_steps=STEPS)
        for t in L.standins():
            m.lib.add(t)
        N = 'simpos##network_node_name'
        self.assertEqual(K.call_class_method(m, 'simpos##network_subsystem', 'is_installed', []), [])
        self.assertEqual(K.call_class_method(m, N, 'network_type', [K.Str('icpsi108'), K.Var()]), [])
        (_l, _n, st), = K.call_class_method(m, 'simpos##network_listener', 'create',
                                            [K.Var(), K.Atom('notify'), K.Var()])
        self.assertEqual(st, 901)


if __name__ == '__main__':
    unittest.main()
