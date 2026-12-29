# SIMPOS's TCP/IP system (2026-12-27)

The SIMPOS side of TCP/IP: `net_spawn`, FTP, TELNET, mail, talk, Sun RPC, the
remote printer, remote objects (ROAM) and the files of other PSIs. The PIMOS
side is [`../network.md`](../network.md) (N1-N3); there the held "Login PIMOS" runs
over these classes, with what they lacked for it. LIA-net,
the PSI's other network, is another piece of work (branch `cloud/lia-net`,
`../lia_net.md` there).

    python3 -I psi/tcpip_demos.py [NAME ...] [--png DIR]     # menu cgs cgsnet talk telnet mail
    python3 -I psi/test_tcpip.py                             # the tests

## 1. What is held

No class of SIMPOS's TCP/IP system is held as code. Every member of every held
archive was searched by content for the names below (2026-12-27, one nested
level). What there is:

| Held | What it gives |
|---|---|
| `net_config.dat` (GRAPE's `install/`, IFS No. 29; "version SIMPOS 7_han 91/07/19"). HELD-SOURCE | the network menu, the classes initiated and the servers started at the boot, the numbers of the programs that can be started |
| `pimfep##net_spawn_user` (pimfep.ptf). HELD-COMPILED | the whole of `spawn/7`: used as it is (`simpos##net_spawn_user` inherits it) |
| `pimfep##pimos_tcpip_socket`, `pimos_socket_receiver`, `pimos_remote_login_server`, `remote_pimfep_executor`; `xrmonitor.esp` | every selector of `tcpip_socket`, `telnet_terminal`, `ascii_coder`, `tcpip_host_table`, and the form of an address |
| GRAPE `start.talk`, `input.talk`, `output.talk` (IFS No. 29). HELD-SOURCE | a talk between two PSIs, run as it is |
| gog-esp `CGS_INSTALLER.esp` (IFS No. 52). HELD-SOURCE | every command of `ftp_user`; files by `NODE::` |
| Kappa-II `kap_serv.esp`, `kap_servP.esp` and their C client (IFS No. 12). HELD-SOURCE | `as_rpc_server_tcp`, `pmap_client`, `get_request` |
| Kappa-II `RITRAPP.ESP`; `pimmutil##rpc`. HELD-SOURCE, HELD-COMPILED | the calls of `remote_object` |
| TR-283, TR-524; IPSJ 114013, 114016, 114017, 36239. PRINTED, PROSE | ROAM's message and tags; the file server's commands; the remote printer; what mail did |

The classes are ESP stand-ins in a directory of their own,
`psi/standin_tcpip/`, each method with its LABEL. `psi/tcpip.py install` adds
them to one PSI, in place of `psi/standin/`'s of the same name. A PSI without
TCP/IP is as before: `:is_installed(#tcpip_network_subsystem)` fails there, and
PIMOS writes CANNOT MAKE A TCPIP LOGIN SERVICE!!

## 2. The transport (OURS)

`psi/tcpnet.py`: the host's own TCP and UDP sockets, bound to 127.0.0.1 only.
Several PSIs share a host, so a PSI's address and port are not the host's: each
bound port gets a free port of the host, published as a file in the net's
directory. A name with no file is refused, so nothing outside the host can be
reached. The addresses in `host.dat` are RFC 5737's, no machine's.

A process that waits sleeps on a stream; kl0's idle hook asks the sockets and
puts to the stream what has come (`tcpip_driver.esp`, `Psi.idle`). Everything
above that is ESP, but the packing of octets (`tcpip.py` `texts()`, `Roam`).

An address is 16 bytes: `02 00`, the port and then the IP address, each its low
byte first. HELD: `pimfep##net_spawn_user`'s `server_name/3`, run on kl0, makes
`@0200D0076C0200C0...` of 192.0.2.108 and port 2000.

## 3. The parts

| Class | Label | What runs |
|---|---|---|
| `tcpip_network_subsystem`, `tcpip_network_configuration` | INFERENCE, OURS | the boot, driven by the held `net_config.dat` |
| `network_menu` | OURS, from the file's `@tcpip_menu` | its tools that are here: FTP, TELNET, MAIL (and TALK beside `cloud/lia-net`) |
| `tcpip_socket`, `tcpip_host_table`, `network_node_name` | INFERENCE (held callers) | `host.dat`: the name HELD, the form OURS |
| `net_spawn_user`; `tcpip_spawn`; `nline`; `as_server_program` | held; INFERENCE | a program by its name, its class's or its number; the packets' layouts OURS |
| `sdatagram`, `ndatagram` | INFERENCE | UDP, in place of the loopback of `psi/standin/sdatagram.esp` |
| `ftp_user`; `ftp_spawn_server`; `ftp` | INFERENCE; OURS (RFC 959); RECONSTRUCTED | gog's installer; Python's ftplib; the window |
| `telnet_terminal`; `telnet` | INFERENCE; RECONSTRUCTED (RFC 854) | pimfep's held control server, `help`, `status`, `bye` |
| `tcpip_mail`, `_receiver`, `_awaker`, `_route_table` | names HELD; RECONSTRUCTED-FROM-MANUAL (IPSJ 36239), RFC 821 and 822 | several recipients, notice, list, show, print, save, delete, the bulletin board (`bboard@NODE`); a mail kept while the other machine is off; one returned |
| `as_rpc_server_tcp`, `get_request`, `pmap_client` | INFERENCE, RFC 1057 and 1014 | Kappa-II's held server, every procedure |
| `remote_object`, `as_remote_object` | RECONSTRUCTED-FROM-MANUAL (TR-283, TR-524) | §4 |
| `net_file_server` | RECONSTRUCTED-FROM-MANUAL (IPSJ 114016) | §5 |
| `remote_printer`, `net_print_send` | RECONSTRUCTED-FROM-MANUAL (IPSJ 114017) | `:create(#virtual_printer, Name, Node, P)`: a job of the other PSI's spooler |
| `network_login_user` | INFERENCE | every machine of `host.dat` asked in turn |

Talk: GRAPE's own runs. `simpos##talk` is not made here a second time:
`cloud/lia-net` has one, and it ran over these classes unchanged when the two
branches were merged in a scratch copy (2026-12-27; its table of nodes read from
an `nclia.dat`). The branches merge with no conflict.

## 4. Remote objects (ROAM)

PRINTED (TR-283 App. 2): the message's fields and the tag of each kind of term.
`x_id` is Kappa's (`:is_remote(Obj) :- Obj!x_id == 0`). OURS: the widths and the
byte order; the tables of exported and imported objects are the PSI's, not each
process's; the spawn server starts the server process, in place of a controller
process; no extra field is sent, so buffers and markers do not travel.

Kappa-II's own data base was not started for this: `kappa##kappa` is a small
class of the tests in the RPC and ROAM runs.

FINDING: most methods of `kappaRITR_application_interface` are made by its macro
bank (`command(open,2);`, a macro whose expansion is a whole clause). espc does
not expand that form and says nothing, so `open/2` and some fifty more are
missing from the compiled class. The methods written out run.

## 5. Files of other PSIs

A pathname `NODE::>sys>...` in `directory` (`retrieve`, `retrieve_with_wildcard`,
`delete`, `make`), `file_utility` `copy` and `standard_input_file` goes to the
node's `net_file_server`. PRINTED: its commands `open`, `make`, `close`,
`dispose`, `read`, `write`, and NETCP's `DIR-REQ`. The held installer copies its
files this way when the other PSI has no FTP server. Not done: writing one
through a `standard_output_file`, and the binary file classes of TR-524 on ROAM.

## 6. Findings on the held programs

- `pimfep##remote_pimfep_executor` looks for a line's end from its place in the
  line to the length of the last piece (`$or$14/6` @466), so it can miss one when
  a line comes in several pieces. The `telnet` here sends whole lines until the
  other end echoes, as RFC 854 has it.
- Its `opening_message/3` (@366-371) builds `[.., High << 8 | Low]`: a list whose
  tail is an integer, not the port. Its message then shows a wrong port.
- `blt 5a` is `exclusive_or_string_elements` (INFERENCE): it stands between
  `and` (58) and `complement` (5b), and both held uses clear a string with itself.

## 7. Not done

- `x_server` (number 8): an X display on the PSI's screen. Only its name is held.
- `tcpip_network_broadcasting`, `tcpip_configuration_manipulator`,
  `tcpip_controler`, `tool_main`, `gateway_table`: names alone.
- FTP's journal (`@FTP @@journal no;`): always `no`.
- GRAPE's several participants on two PSIs: the datagrams are tested, its
  session is not.
- Kappa-II's remote server (`REMUSR.ESP`) and its real data base behind RPC.
