# PIMOS on the network: stages N1 to N3 (2026-12-27)

What `gaps_plan_2026-12-27.md` "Networking" calls N1, N2 and N3, on
ref/native. The PIMOS side is ICOT's own code throughout. Ours is the FEP's
end of it, because the real FEP needs a PSI.

    python3 ref/native/demo.py none --shell --n 4 --net
        [network: PIMOS's port 5023 is 127.0.0.1:5023]
        [network: tcpip logins at icpsi108: python3 ref/pimm/fep_remote.py DIR]

    telnet 127.0.0.1 5023                         TELNET: any client of the host
    python3 ref/pimm/fep_remote.py DIR            the tcpip login, from a terminal
    python3 -I psi/tcplogin.py user DIR --png .   the tcpip login, from SIMPOS
    python3 psi/tcplogin.py ~/pim-checkpoints/slim.pkl --png .
                                                  the same, the FEP a SIMPOS too

Without `--net` nothing listens and PIMOS prints CANNOT MAKE A TCPIP LOGIN
SERVICE!! as before. **Only 127.0.0.1 is ever bound or connected to.** The
held `pimos.logins` has empty passwords, so anyone who reaches the port is in.

`--net-port P=H` puts PIMOS's port P on the host's port H, 0 for any free one
(the tests, side by side). `--net-dir DIR` names the directory where the
nodes of the net find each other's ports (`psi/tcpnet.py`).

`--fep` and `--node` (`ref/pimm/fep_multi.py`) go with `--net`: a name given by
`--node` is that FEP, any other name a node of the net (OURS).

## 1. Held and ours

| Part | Grade |
|---|---|
| PIMOS's sockets, TELNET server, TELNET login, tcpip login (`bios/fep_module/soc_dvc.kl1`, `server/fep/socket/`, `server/telnet/`, `tlogin.kl1`, `login.kl1`) | **HELD**, the objects run as they are |
| `pimos.conf` | HELD. ICOT has two forms of the login line, 44 (a comment) with `{0,telnet(5023),0}` and 45. With `--net` 44 is in force and 45 the comment: OURS, the `%` moved |
| `pimos.telnet`, who may come by TELNET | in no archive. Form HELD (`tlogin.kl1` `io_node_check`), text OURS: every user of `pimos.logins`, from 127.0.0.1, the I/O node this FEP, the SIMPOS user pmpsi |
| The socket requests and replies, 801-812 (`ref/pimm/fep_socket.py`) | HELD; the odd string's extra byte and the time-outs' 0 READ in `pimfep##pimos_tcpip_socket`; seconds INFERENCE |
| The host's sockets under them (`ref/pimm/fep_net.py`) | OURS |
| The login's messages, the call back, 902, 903, 901 (`ref/pimm/fep_remote.py`) | HELD-CAPTURED: written from what the compiled classes send (`psi/tcplogin.py --wire FILE`) |
| `nline`'s frame, the two spawn packets, how a node's port is found | OURS (`psi/standin_tcpip/`, `psi/tcpnet.py`) |
| The login from SIMPOS: requester, server, replier, both front ends (`pimfep`) | **HELD**, run as compiled |

## 2. N1: sockets

`fep_socket.SocketService` (Quixote's, 2026-12-27) keeps the devices; its
network is now an interface that `HostNet` implements with real sockets.
Listen, accept, connect by address and by name, options, time-outs, getb,
putb, abort. A connect to anything but this host is `{Id, 5}`, on purpose.

`docs/shell_probe_2026-12-27_net/soct.kl1` is a KL1 program on them; a run:

    [2] soct:serve(7001, R).            a client sends abc, Hello and goes
     R =[{127,0,0,1},3,5,disconnected]
    [3] soct:call(string#"localhost", 7002, R).
     R =[112,105,110,103,33]            "ping" sent, "ping!" back

While PIMOS is quiet, `demo.py` sleeps on the sockets. While it runs, a thread
has PE 0 ask the FEP when something has come (the attention key's file, a poll
and nothing more), so the emulator needed no change.

`bsv/PimmFepEmu.bsv` has the device too, with the card's script for its far
side (`call`, `data`, `gone`); tape `direct_socket`, 19 events. A board also
needs an Ethernet and TCP to give those events and take the bytes of the
putbs, which the emulator drops. It lacks §4's service.

## 3. N2: TELNET

A session, typed at Linux's `telnet` (2 PEs; the compiler's lines cut):

    $ telnet 127.0.0.1 5023
    *** Welcome to PIMOS *** (Ver 3.600)
    login: pimos
    password:
    password of FEP[pmpsi@0]:
    Shell>> cn
    Current node   = 0
    Number of node = 2
    Shell>> who
    pimos:  0  27-Dec-2026  21:24:41  0  0  pmpsi  telnet
    pimos:  0  27-Dec-2026  21:24:38  0  0  pmpsi  local
    Shell>> compile
    ** KL1 Compiler **
    COMPILE> !package work
    COMPILE> klicshim
    COMPILE> nq13_s0
    "work:: main" Loaded
    COMPILE> !exit
    Shell>> work::main:main
    73712
    Shell>>

Both passwords are empty. Several users at once, the Listener, Control-C and
`telnet`'s own interrupt (IAC IP), rubout and "are you there" work. PIMOS has
no logout command: close the connection.

## 4. N3: the tcpip login

The boot now says `TCPIP  LOGIN SERVICE STARTS ***`. The FEP listens at port
2010 of the node icpsi108. A user's node sends the login; PIMOS's texts come
back on that connection; then PIMOS makes the shell's window **on the user's
node**: the FEP starts `pimfep##remote_pimfep_invoker` there (port 2000), which
calls back, and PIMOS's own packets go over the two lines. The user's files
are therefore those of the user's node, not the FEP's.

Three pairs of ends run: this service with a terminal of the host, this
service with a held SIMPOS, and a held SIMPOS as the FEP with a held SIMPOS
as the user (`simpos/screens/tcpip_login_1_shell.png`, `_2_cn.png`).

The last needed what `docs/simpos/tcpip.md`'s stand-ins lacked, each read
from its held caller's cells: `tcpip_socket` `receive_request/2`,
`sense_receive_completion/4`, `set_receive_completion_timeout/2`,
`get_socket_name/4`, `grant/2`; `nline` `listen/4`, with the slot `accept`;
`tcpip_host_table` `get_name/4`; `hex_converter`; `version`;
`str_machine_id`; buffers of 32-bit elements; a real wait in `alarm_watch`.
**Corrected there:** `tcpip_socket` `send/5`'s size is in bytes, not elements
(the held callers give 1024 for 512 elements of 16 bits).

## 5. Findings

- **The held TELNET shows a password when its caller is quick.** Its echo is
  set by the reads the login has asked for. ICOT's patch of 94/1/10
  (`pimm_patch_tel360E.sav`, the one predicate it changes, `telnet_line`)
  takes a line that comes before a read as echoed, and leaves the read's own
  setting for the next line. A host's `telnet` answers the greeting's options
  at once, before the login reads, so every later question is one behind: the
  password was echoed and the first command was not (OBSERVED). `fep_net.QUIET`
  (OURS) gives PIMOS a TELNET caller's bytes 0.1 s after PIMOS last sent any.
- `make_telnet` is started for any `telnet(Port)` entry of `pimos.conf`; the
  commented line in `rsc_init.kl1` 44 is not needed.
- With the telnet entry in `pimos.conf` and no `pimos.telnet`, a user
  whose password is right is told `Sorry! Please make a TELNET USER FILE.`
- A login's ID on this service starts at 1: 0 is the FEP's own user's. The
  held server gives the smallest number free in one table (§6.5 of
  `fep_services.md`).

## 6. Tests

| | |
|---|---|
| `ref/pimm/test_fep_net.py` | 23 tests, 3 s, no PIMOS |
| `psi/test_tcplogin.py` | the held ends, PIMOS from a tape, 10 s |
| `ref/native/shell_check.py` cases `sockets`, `telnet`, `telnetint`, `rlogin` | with PIMOS |
| `bsv/run_fepemu.sh` | tape `direct_socket` on three simulators |

Planted bugs: `tools/injections/fep_net.json` (22), `shell_check.py`'s header
(7), and four in `PimmFepEmu.bsv`, each failing `direct_socket` alone: the odd
string's size, no `[6]` for an aborted getb, a port given twice, the highest
of two waiting accepts served.

## 7. What N4 and N5 now need

- **N4 (SIMPOS's "Login PIMOS" over TCP).** The login itself runs, as two
  processes on one host. Left: `psi/tcpnet.py` finds a node's port in a
  directory, so two hosts need a real address and port in `host.dat`, and a
  decision to bind something other than 127.0.0.1; services 700 to 704, which
  PIMOS sends to a named node, are only tried with windows, files and string
  I/O; MENDELS's route over it, its tape compared; ref/psinative as the user's
  PSI.
- **N5 (I/O nodes on other machines).** §4's lines already carry PIMOS's
  packets to another node. Left: a node with no login on it (`pimos.conf`'s
  second FEP), files on it for a compiler run, and the two-host demo.
- **A board**: an Ethernet MAC, TCP/IP and §4's service beside
  `PimmFepEmu.bsv`.
