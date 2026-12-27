#!/usr/bin/env python3
"""Several front-end processors, and a remote one (2026-12-27): OURS.

    python3 ref/pimm/fep_multi.py        the self test

What is HELD, and what each class here stands for:

  A second FEP on the SCSI (`Unit`).  PIMOS's own code finds and numbers
  the FEPs: every device of type `processor` the bus scan found
  (bios/boot/scsi_man.kl1, bios/fep_module/scsi_fep.kl1 fep_config/2)
  gets a FEP link, and bios/boot/bios.kl1 get_only_boot_fep_stream0/8
  puts the one named by the CSP's parameters (unit 7) first: FEP 0, the
  master; the others follow in the order of the scan, 1 and up.  A
  program reaches number N by general_request(N, User, Password)
  (e-rsc.tex "How to acquire a request device"; "As for systems with a
  slave FEP, the integers 0 to 3 are used", e-tuning.tex 83).
  OURS: the slave sits on the same bus as the master, at another unit
  (5, 4, 3).  PIM/m had a SCSI port every 8 PEs (TM-1213 2) and
  scsi_conf.kl1 names the ports of a 2-FEP machine {1,0,0,6} and
  {5,0,0,6} (its kl1_network case); this machine has the one port on
  PE 0 (pimm.py i_scsi_where), so its FEPs share it.  To PIMOS a FEP is
  {port, unit} either way.

  A remote FEP (`Link`, `RemoteFep`): general_request(Fep, Node, User,
  Password) with Node a name makes PIMOS put that name in the Node
  argument of 104, 201-205, 240, 310, 601 (bios/fep_module/*_dvc.kl1).
  The FEP then hands the device to the FEP of that node over the network,
  and passes its messages on both ways.  READ in pimfep.ptf
  (docs/fep_services.md 6.6):
    902 remote_echo_check  the first message on a new stream; the other
        side echoes it (pimfep_message_receiver receive_first_message/2
        gives up on any other first message: a network error)
    900 creation_fail  the other side says so before its answer to a
        creation that failed (create_device/4, $or$4/3); the asking side
        forgets the device (refute_internal_command/4)
    903 device_end  the other side, after the {Id, 1} of a close
        (as_pimos_device close/3); never sent on the PIM/m's own link
        (fep_scsi_output put/4)
    901 all_device_end  {0, 901} to a node none of whose devices is left
        (delete_remote_stream/2), and its answer (check_fep_end/4)
    10  after a network error every device of that node is answered
        {Id, 10}, disconnected (network_error/3, network_error_loop/2)
  None of 900-903 reaches PIMOS.
  OURS: the network is a pair of queues in this process, `wire` its log;
  the message as sent names no node (whether the PSI strips the Node
  argument is not read: is_self_node/2 of the other side would accept
  its own name too); a name nobody has is answered {Id, 5}.

Checked by this file's self test and by ref/native/shell_check.py's mfep
(docs/shell_probe_2026-12-27_leftovers/mfep.kl1, PIMOS's own code on both
FEPs).  Injections, OBSERVED (2026-12-27, each in a private copy; mfep at
N = 2):
  slave_absent  the slave refuses its own unit: bus.scan; mfep: one FEP
                found, every goal on FEP 1 and its window
  nameself      FAR taken for this FEP: the test stops at the first link;
                mfep: every goal on FAR
  host          240 names every FEP PSI: host; mfep: the two host goals, mix
  noecho        no 902 first: the test stops at open ([10]); mfep: every
                goal on FAR
  no900         a failed creation without its 900: fail.900, fail.forgotten,
                all.901, all.gone, down; mfep PASS
  no903         a close without its 903: close.903, all.901, all.gone, down
  leak903       903 passed on to PIMOS: close, all.901, all.gone, down;
                mfep PASS (PIMOS drops a packet for a device that has ended)
  errone        a network error tells one device of two: down
  (demo.py) oneworld  the other FEPs share one directory: mfep, the reads
                that tell them apart; noidle  a slave's typed line is never
                delivered: mfep, both windows
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fep as fepm  # noqa: E402

CREATION_FAIL, ALL_DEVICE_END, ECHO_CHECK, DEVICE_END = 900, 901, 902, 903
INTERNAL = (CREATION_FAIL, ALL_DEVICE_END, ECHO_CHECK, DEVICE_END)
DISCONNECTED = 10                   # pimos.vmac fep#disconnected
# the requests that make a device: {Id, Command, Node, User, Password, ..}
# ({Id, 240, Node} makes one that ends with its reply)
CREATES = (102, 103, 104, 201, 202, 203, 204, 205, 240, 310, 601, 801, 802)
SLAVE_UNITS = (5, 4, 3)             # OURS; 7 the master, 6 PIM/m itself, 2 the disk


def node_name(arg):
    """the Node argument as text: "" (0 or empty) is this FEP itself"""
    if not isinstance(arg, bytes) or not arg:
        return ''
    return fepm.unjis(arg) if len(arg) % 2 == 0 and arg[0] in (0x21, 0x23) else arg.decode('latin-1')


class Node(fepm.Fep):
    """A FEP with a node name, and other FEPs it can reach by name.
    nodes: {name: a function giving a new RemoteFep's keywords}, shared by
    all the FEPs of one network."""

    def __init__(self, *a, name='PSI', nodes=None, script_login=True, **kw):
        super().__init__(*a, **kw)
        if not script_login:        # nobody logs in from this one
            self.script = [x for x in self.script if x[0] != 'login']
        self.name, self.nodes = name, {} if nodes is None else nodes
        self.links = {}             # node name -> Link
        self.remote = {}            # device id -> Link

    def packet_message(self, dev, msg):
        """One whole message from PIMOS: a remote device's goes to its
        FEP; the reply comes by itself"""
        link = self.remote.get(dev)
        if link is None and dev >= 0 and len(msg) > 1 and msg[0] in CREATES and not self.known(dev):
            name = node_name(msg[1])
            if name not in ('', self.name):
                link = self.link(name)
                if link is None:
                    return [fepm.ABNORMAL]
                self.remote[dev] = link
                msg = [msg[0], b''] + msg[2:]
        if link is None:
            return super().request(dev, msg)
        link.send(dev, msg)
        return None

    def request(self, dev, msg):
        got = self.packet_message(dev, msg)
        if got is not None and msg[0] == fepm.FEP_ATTRIBUTES and got[0] == fepm.NORMAL:
            got[3] = fepm.jis(self.name)        # 240's Host: this node's name
        return got

    def link(self, name):
        if name not in self.links:
            if name not in self.nodes:
                return None
            self.links[name] = Link(self, name, self.nodes[name]())
        return self.links.get(name)

    def idle(self):
        return super().idle() or any(k.far.idle() for k in list(self.links.values()))


class RemoteFep(Node):
    """The other side of a link: a pimos_scsi_front_end of the type
    remote_fep (remote_pimfep_invoker), serving one asking FEP"""
    link_back = None
    first = True

    def receive(self, dev, msg):
        if self.first:
            if msg != [ECHO_CHECK]:
                self.link_back.network_error()
                return
            self.first = False
        if msg == [ECHO_CHECK]:
            self.answer(dev, [ECHO_CHECK])
        elif msg == [ALL_DEVICE_END]:
            self.answer(dev, [ALL_DEVICE_END])
        else:
            made = self.known(dev)
            reply = self.request(dev, msg)
            if reply is None:
                return
            if reply == [fepm.ABNORMAL] and msg[0] in CREATES and not made:
                self.answer(dev, [CREATION_FAIL])
            self.answer(dev, reply)
            if msg == [fepm.CLOSE]:
                self.answer(dev, [DEVICE_END])

    def answer(self, dev, reply):
        self.messages.append(('<', dev, reply))
        self.link_back.receive(dev, reply)


class Link:
    """The stream between an asking FEP (near) and the FEP of a node"""

    def __init__(self, near, name, far):
        self.near, self.name, self.far = near, name, far
        far.link_back = self
        self.wire = []              # ('>' or '<', device id, message), in order
        self.echoed = self.down = False
        self.send(0, [ECHO_CHECK])

    def devices(self):
        return [d for d, k in self.near.remote.items() if k is self]

    def send(self, dev, msg):
        self.wire.append(('>', dev, msg))
        self.far.ticks = self.near.ticks
        self.far.receive(dev, msg)

    def receive(self, dev, msg):
        self.wire.append(('<', dev, msg))
        if msg[0] not in INTERNAL:
            self.near.answer(dev, msg)
            # a 240's device ends with its reply, no close
            last = [m for w, d, m in self.wire if w == '>' and d == dev][-1:]
            if last and last[0][0] == fepm.FEP_ATTRIBUTES:
                self.forget(dev)
            return
        if msg[0] == ECHO_CHECK:
            self.echoed = True
        elif msg[0] in (CREATION_FAIL, DEVICE_END):
            self.forget(dev)
        elif msg[0] == ALL_DEVICE_END:
            self.near.links.pop(self.name, None)

    def forget(self, dev):
        if self.near.remote.pop(dev, None) is not None and not self.devices() and not self.down:
            self.send(0, [ALL_DEVICE_END])

    def network_error(self):
        """The network fails: {Id, 10} for every device of the node"""
        self.down = True
        self.near.links.pop(self.name, None)
        for dev in sorted(self.devices()):
            del self.near.remote[dev]
            self.near.answer(dev, [DISCONNECTED])


class Unit:
    """A slave FEP as a device on the bus: fep.Fep(targets={unit: Unit})"""

    def __init__(self, slave, unit):
        self.fep, self.path = slave, slave.name
        slave.UNIT, slave.ABSENT = unit, ()

    def command(self, lun, cdb, length, direction, data):
        """None: a RECEIVE with no reply made yet"""
        return self.fep.command(self.fep.UNIT, lun, cdb, length, direction, data)


def self_test():
    bad = []

    def check(name, got, want):
        ok = got == want
        print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ': %r, not %r' % (got, want)))
        if not ok:
            bad.append(name)

    files = {'far.txt': b'on the far node'}

    def far():
        return RemoteFep(lambda p: files.get(fepm.unjis(p)), name='FAR', script_login=False)
    J = fepm.jis
    near = Node(lambda p: b'here' if fepm.unjis(p) == 'far.txt' else None, name='NEAR', nodes={'FAR': far})

    def ask(dev, *msg):
        n = len(near.messages)
        near.packet(fepm.struct.pack('>ii', dev, 0) + fepm.pack_message(list(msg)))
        return [m[2] for m in near.messages[n:] if m[0] == '<' and m[1] == dev]
    check('own', [ask(20, 201, b'', 0, 0, J('far.txt')), ask(20, 210, 99)], [[[1]], [[1, b'here']]])
    check('own.name', ask(21, 201, J('NEAR'), 0, 0, J('far.txt')), [[1]])
    check('open', ask(22, 201, J('FAR'), 0, 0, J('far.txt')), [[1]])
    link = near.links['FAR']
    check('echo', link.wire[:2], [('>', 0, [902]), ('<', 0, [902])])
    check('read', ask(22, 210, 99), [[1, b'on the far node']])
    check('fail', ask(23, 201, J('FAR'), 0, 0, J('none')), [[5]])
    check('fail.900', [w[2] for w in link.wire if w[:2] == ('<', 23)], [[900], [5]])
    check('fail.forgotten', 23 in near.remote, False)
    check('host', [r[0][3] for r in (ask(24, 240, b''), ask(25, 240, J('FAR')))], [J('NEAR'), J('FAR')])
    check('close', ask(22, 60), [[1]])
    check('close.903', [w[2] for w in link.wire if w[:2] == ('<', 22)][-2:], [[1], [903]])
    check('all.901', link.wire[-2:], [('>', 0, [901]), ('<', 0, [901])])
    check('all.gone', (near.links, near.remote), ({}, {}))
    check('nobody', ask(26, 201, J('NOWHERE'), 0, 0, J('far.txt')), [[5]])
    check('internal', [m for m in near.messages if m[0] == '<' and m[2][0] in INTERNAL], [])
    ask(27, 104, J('FAR'), 0, 0), ask(27, 110), ask(28, 201, J('FAR'), 0, 0, J('far.txt'))
    link = near.links['FAR']
    link.far.script.append(('getl', 'hi'))
    n = len(near.messages)
    check('getl', (near.idle(), near.messages[n:]), (True, [('<', 27, [1, J('hi')])]))
    n = len(near.messages)
    link.network_error()
    check('down', near.messages[n:], [('<', 27, [10]), ('<', 28, [10])])
    check('again', ask(29, 201, J('FAR'), 0, 0, J('far.txt')), [[1]])
    # two FEPs on one bus: the scan finds both, and each keeps its own
    slave = Node(lambda p: b'slave', name='SLAVE', script_login=False)
    bus = fepm.Fep(lambda p: b'master', targets={5: Unit(slave, 5)})
    inquiry = bytes([0x12, 0, 0, 0, 255])
    check('bus.scan', [bus.command(u, 0, bytes(5), 0, 0, b'')[0] for u in (3, 5, 7)],
          [fepm.NO_DEVICE, 0, 0])
    check('bus.inquiry', bus.command(5, 0, inquiry, 255, 2, bytes(255)), (0, bytes([3, 0, 7, 0, 0])))
    receive = bytes([8, 0x20, 0, 16000 >> 8, 16000 & 255])
    check('bus.held', bus.command(5, 1, receive, 16000, 2, bytes(16000)), None)
    for unit in (5, 7):
        for m in ([201, b'', 0, 0, J('x')], [210, 99]):
            p = fepm.struct.pack('>ii', 16, 0) + fepm.pack_message(m)
            bus.command(unit, 0, bytes([10, 0, 0, 0, len(p)]), len(p), 1, p)
    got = [[bus.command(u, 1, receive, 16000, 2, bytes(16000))[1][8:] for _ in range(2)][1] for u in (5, 7)]
    check('bus.own', got, [fepm.pack_message([1, b'slave']), fepm.pack_message([1, b'master'])])
    print('fep_multi: %s' % ('FAIL %s' % ' '.join(bad) if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(self_test())
