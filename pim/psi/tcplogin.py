#!/usr/bin/env python3
"""SIMPOS's "Login PIMOS" over TCP/IP (stage N3 of
docs/gaps_plan_2026-12-27.md, "Networking"; docs/network.md).

    python3 psi/tcplogin.py ~/pim-checkpoints/slim.pkl [--png DIR] [--record TAPE]
        PIMOS on ref/native, booted with the held pimos.conf as it is; its
        front end is the PSI icpsi108, the user sits at the PSI icpsi123
    python3 -I psi/tcplogin.py replay psi/tcplogin_tapes/login.json [--png DIR]
        the two PSIs, PIMOS's side from the tape

    python3 -I psi/tcplogin.py user DIR [--png DIR]
        the user's PSI alone, PIMOS a `demo.py --shell --net` (the line
        `[network: tcpip logins ..` has DIR): the held requester and front
        end against the stand-in FEP's service, ref/pimm/fep_remote.py

HELD, run as compiled (pimfep): the requester, pimos_remote_login_server and
its replier, the front end, the remote front end and its spawn client; and
PIMOS with its login service.  OURS: this harness; TCP/IP is psi/tcpip.py's
(docs/simpos/tcpip.md), on 127.0.0.1.  psi/lianet.py `login` is the same over
LIA-net.
"""
import json
import os
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for _d in ('ref/pimm', 'asm', 'tools'):
    sys.path.append(os.path.join(HERE, '..', _d))
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import lianet  # noqa: E402
import tcpip as T  # noqa: E402

FEP, USER = 'icpsi108', 'icpsi123'              # HELD names (e-network.tex, net_config.dat)
# HELD: the line e-network.tex has the user add to net_config.dat
LINE = '2010,pimos_remote_login_server;'
STEPS = 8000000                 # a login takes under 400,000 (MEASURED)
TAPE = os.path.join(HERE, 'tcplogin_tapes', 'login.json')
# OURS: starts the front end (as fep_bridge.BOOT and lianet.FRONT_END do)
FRONT = '''class login_front has nature as_program;
attribute fe_in := 0, fe_out := 0;
instance
:goal(_) :- :create(#pimfep##pimos_scsi_front_end, pimscsi, "%s", #login_front!fe_in, #login_front!fe_out, FE),
    :create(#process, P), :activate(P, FE);
end.''' % FEP


class Front(T.Psi):
    """The PSI that is PIMOS's front end.  ANSWER: PIMOS's side (raws -> raws)"""

    def __init__(self, net, answer, **kw):
        super().__init__(FEP, net, texts=[FRONT], programs=['login_front'], conf=T.config(LINE), limit=60, max_steps=STEPS, **kw)
        self.answer, self.streams = answer, []
        for name in ('fe_in', 'fe_out'):
            (s,) = K.call_class_method(self.m, 'simpos##stream', 'create', [K.Var()])
            self.m.set_slot(K.ClassRef('simpos##login_front'), name, s[0])
            self.streams.append(s[0])
        self.fe_out = self.streams[1]
        self.up = threading.Event()

    def idle(self, m):
        got = self.answer(FB.PsiSide.take_output(self))
        if got:
            return [(self.streams[0], FB.to_str32(raw)) for raw in got]
        if self.net.bound:
            self.up.set()                       # it listens: the user may come
        return super().idle(m)


def from_tape(exchanges):
    """PIMOS's side from a tape.  What the front end sends comes as the
    sockets have it, so it is held to be the recorded packets, each device's
    in the recorded order, and an exchange's answer is given when all that
    PIMOS had been sent by then has come (OURS; lianet.from_tape, on a net
    with turns, asks for the same exchanges)"""
    left, come = [e for e in exchanges if e['from_psi'] or e['to_psi']], []

    def answer(out):
        come.extend(r.hex() for r in out)
        got = []
        while left and not set(left[0]['from_psi']) - set(come):
            for raw in left[0]['from_psi']:
                come.remove(raw)
            got += [bytes.fromhex(r) for r in left.pop(0)['to_psi']]
        later = [raw for e in left for raw in e['from_psi']]
        for raw in come:
            if raw not in later:
                raise AssertionError('the front end sent %r, not in the recorded run' % (FB.show(bytes.fromhex(raw)),))
        return got
    answer.left, answer.come = left, come
    return answer


def login(answer, net=None, lines=('cn',)):
    """the two PSIs: the user logs in as pimos and types LINES"""
    net = net or tempfile.mkdtemp()
    fep = Front(net, answer)
    user = user_psi(net, lines, lambda p: fep.up.is_set())
    fep.until = lambda p: user.over
    return fep, user


def user_psi(net, lines=('cn',), ready=0.5):
    batches = [(ready, FB.login_script((FEP, 'pimos', ''))), (1.5, T.shot('login_1_shell'))]
    batches += [(0, FB.shell_script(lines)), (1.5, T.shot('login_2_cn'))]
    return T.Psi(USER, net, conf=T.config(LINE), batches=batches, limit=60, max_steps=STEPS)


def main(argv):
    def opt(name):
        return argv[argv.index(name) + 1] if name in argv else None
    if len(argv) < 2:
        print(__doc__)
        return 2
    tape, answer = [], None
    if argv[1] == 'user':
        psis = [user_psi(argv[2])]
    elif argv[1] == 'replay':
        with open(argv[2]) as f:
            answer = from_tape(json.load(f)['exchanges'])
    else:
        import longrun_ipl as L
        pim = lianet.pimos(argv[1], open_file=L.kernel_file)
        answer = lianet.answering(pim, tape)
    if answer is not None:
        psis = login(answer)
    sent = []
    if opt('--wire'):
        for p in psis:
            def tap(n, data, p=p, old=p.net.op_send):
                sent.append('%s %d %s' % (p.node, n, bytes(data).hex()))
                return old(n, data)
            p.net.op_send = tap
    T.run(*psis)
    if opt('--wire'):
        with open(opt('--wire'), 'w') as f:
            f.write('\n'.join(sent) + '\n')
    if argv[1] == 'replay':
        print('exchanges left: %d' % len(answer.left))
    elif answer is not None:
        print(repr(pim.window()))
        pim.finish()
    if opt('--record'):
        os.makedirs(os.path.dirname(os.path.abspath(opt('--record'))), exist_ok=True)
        with open(opt('--record'), 'w') as f:
            json.dump(dict(exchanges=tape), f, indent=0)
            f.write('\n')
    for p in psis:
        for name, png in p.shots.items():
            if opt('--png'):
                path = os.path.join(opt('--png'), 'tcpip_%s.png' % name)
                with open(path, 'wb') as f:
                    f.write(png)
                print(path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
