# LIA-net: what is held, the specification, the recreation

Owner, 2026-12-27: "Is LIA-net documented? If so recreate it if we don't
have it." It is documented, in prose and by held callers. **No network code
of SIMPOS is held.** This page records the search (§1), the specification
(§2-§6) and the recreation (§7).

Labels are those of `tools/agent_rules.md`. *HELD* means a held file says
it. *HELD-CALLER* means compiled or source code that is held calls it so:
the selector, the argument order and the value tested are facts, the body
is not. INFERENCE and OURS are marked where they occur.

LIA-net is the PIMOS manual's name (HELD, `pimosman.tar.Z`
`Eman/e-network.tex`, "LIA network"). ICOT's papers call it PSI-net.

## 1. The search (2026-12-27)

Every held archive was read by content and recursively (tar, gzip,
compress, zip, bzip2 inside each other): 3,373 files under `docs/nonlocal/`,
which includes `cmu/meta/`, and the 157 files of `pim-held`, each member as
bytes and, where every other byte is zero, as 16-bit text. Not read: one LHA
archive (`djcup380.lzh`, cu-Prolog for the PC). Patterns: `network_subsystem`,
`network_message`, `network_manager`, `network_listener*`,
`as_server_program`, `net_talk*`, `talk_input*`, `talk_output*`, `nclia`,
`ncp`, `lia_*`, `lib_handler`, `network_timer*`, `network_group*`,
`user_process_profile`, `tcpip_socket`, `:create(#node|socket|cable|plug`,
`LIA-net`, `PSI-NET`.

**Found: no class of the NCP, neither source nor object.** (`ncp` hits are
a KL1 predicate of Quixote, PIMOS and EXAMDS, not the network.) What is held
is the code on both sides of it:

| Held | What it gives |
|---|---|
| `pimosman.tar.Z` `Eman/e-network.tex`, section "LIA-net" (also in `man30.j.ps.Z`, `pimosman.ps.Z`) | the files `>sys>net>process>nclia.dat` and `mylia.dat`, their line format, an example with four numbers per process; how a PSI is set up for the lia login |
| `pimfep.ptf` `pimos_remote_login_server`, `pimos_remote_login_replier`, `as_pimos_login_requester` (compiled) | **the whole lia login, both ends**, as callers of `network_listener`, `user_process_profile`, `network_address_table`, `network_node_name`, `network_listener_buffer`, `network_subsystem` |
| `pimfep.ptf` `net_spawn_user` (compiled) | the FEP package's own copy of the spawn client, over `nline`, with `connection_request_packet_v1`, `connection_reply_packet_v1` and `access_status` |
| `pimfep.ptf`, `pimmcsp.ptf` `network_process_name` (compiled) | a profile's address and its process name: `get_profile/2`, `get_address/2`, `consult_process_name/3` |
| `fuzclust.tar.Z` `src/start.talk`, `input.talk`, `output.talk`, `window.talk` (source, IFS No. 29) | GRAPE's **own talk system** between two PSIs: `net_spawn_user`, `as_server_program`, `nline`, `network_listener_buffer` |
| `fuzclust.tar.Z` `install/net_config.dat` | the TCP/IP side's configuration file (SIMPOS 7.x, 91/07/19): the menu TOOLS FTP, TELNET, MAIL, TALK, BROADCAST; spawn's process numbers, 5 `simpos##talk_input`, 6 `simpos##talk_output` |
| `gog-esp`, `gog-kl1` `COMMU.ESP`, `REMOTE_P.ESP`; `kappa2` `kernel/net/` (source) | the same line and server interface, "PSI-NET" in the comments |
| `cil.tar.gz` `ms_ist.esp` 535-600 (source) | `site_names/2`, `site_psi_names/3` of `network_address_table`; `hello/4` of `net_spawn_user` |
| PIMOS `server/login/login/login.kl1` 957-993 (source) | PIMOS asks for the lia service with `io(0,"lia")` |

Not held, named: the LIA interface specification of 1985 (TM-401 reference
[3]); the "Down-sized PSI/SIMPOS PSI Network System Manual"
(`e-network.tex`).

Read 2026-12-28: Takayama and Hattori, IPSJ 29th 4E-7 (1984), the network
subsystem (TM-078 PDF p40-41). Node, socket, cable and plug, sockets found by path name, and the
three processes (user, network manager, LIB handler) are as the later papers have
them. It prints no packet format. In 1984 the remote object mode was still being made.

## 2. The hardware

TM-401 PDF p3-5; IPSJ 33rd 4D-8 (`simpos/subsystems/notes/ipsj.md`).

- A *unit network* is one Ethernet-type coaxial cable. *Composite network*:
  unit networks joined by bridges (BRG), with a network name. Gateways (GW)
  join sites over NTT's DDX packet network. About 100 PSIs in 1987.
- A host is connected by a **LIA** (LAN interface adapter; IPSJ 36239 calls
  it "Line Interface Adapter"), through a transceiver (TC). In the host the
  **LIB** is an IEEE-488 board.
- The **NCLIA** is the network-control LIA: diagnostics, configuration, logs.
  It gives the hosts the configuration.
- The LIA protocol: 1:n, with connection and connectionless; a two-phase
  commit "commitment mode"; full duplex; transparent; **1400 bytes per
  packet** (4D-8).

The frame layout is printed nowhere: ours is OURS (§7.2).

## 3. Addresses and names

TM-401 PDF p8 (folio 7), read on the image: every communicating process has
a **process address**, a 32-bit number unique in PSI-net. A **process
symbolic name** is a string for one or more addresses; one naming several is
a **group name**, for 1:n. The mapping is in a file of each PSI, and a server
host sends changes over the network. The report gives no layout.

`e-network.tex` gives the file (HELD), each line under `@process`:

    icpsi108::spawn0,89,7C,01,00;
    icpsi108::spawn ,89,7C,01,01;
    icpsi108::pimos_remote_login_server,89,7C,01,40;

*NODE*`::`*PROCESS*`,`*Net_No*`,`*LIA_No*`,`*Terminal_No*`,`*process*. The first
three numbers name the node. They are hexadecimal (`7C`).

- **The 32-bit address is these four bytes in this order**: INFERENCE. Four
  numbers of two hex digits are 32 bits; TM-401 says 32 bits; the held server
  takes an address apart with `:segment_node_address(#network_address_table,
  Addr, ^A, ^B, ^C)` and asks `get_node_name/5` with the three parts
  (`pimos_remote_login_server` @6c0-6cd), so an address holds three node
  numbers beside the process.
- `nclia.dat` holds what the NCLIA distributes, `mylia.dat` this PSI's
  additions: INFERENCE from the names and from the manual telling the user to
  edit only `mylia.dat`.
- Two spawn processes, `spawn0` at 00 and `spawn` at 01. What `spawn0` is for
  is UNKNOWN.

## 4. The NCP

TM-401 PDF p5-6 (folios 4-5), read on the image; IPSJ 33rd 4D-9; TR-055 PDF
p20-21; TR-283 PDF p10-11.

- Layers: application, NCP, LIA software. The NCP handles the NCP-NCP
  protocol over the LIA's service and **raises its reliability**. Data moves
  between processes as *message objects*, which hold the data and the objects
  the communication needs.
- **Connection mode** (結合モード): a logical channel is made first; reliable;
  priority data. **Datagram mode**: no connection; reliability and length are
  limited. Both can be 1:n.
- Interfaces: the **network listener interface** (every function; for writers
  of servers), the **simple I/O interface**, the **LIA interface** (direct).
- Objects (4D-9). **node**: a host, with its machine address. **socket**: the
  origin of a communication group at a node; several per node, with a
  node-unique id. **cable**: a logical circuit between two sockets; it does
  the NCP's internal processing. **plug**: the user interface, carrying
  requests and responses between a user process and the NCP's processes, with
  a receive queue; the user takes messages per cable or per plug, in order of
  arrival.
- Processes (4D-9 Fig. 2): **network manager**, **LIB handler**, **network
  timer**. All speak in one common message, the **network message**. The
  manager turns a plug's request into a **LIA command object** for the LIB
  handler. Most of the processing is written in the cable. In 1986 only
  sessions (groups of two) worked; connectionless was being added.

## 5. The interfaces as held code calls them (HELD-CALLER)

Decoded from the cells with `psi/fepread/ptfread.py`: the receiver is in
register *n*-1 and the arguments in registers 0 up. `^` marks an output. A
status `St` is 0 when all is well; `wait/3` alone has another known value.

### 5.1 The network listener (`pimfep`)

| Send | Where |
|---|---|
| `:is_installed(#network_subsystem)` | server @467, replier @2df |
| `:create(#network_listener, ^L, notify, ^St)` | server @471, replier @2e6, requester @4cd |
| `:get_user_profile(#user_process_profile, NameOrNew, 1, ^Profile, ^St)` | server @481 with `"NODE::pimos_remote_login_server"`; requester @5f3, replier @2f6 with the atom `new` |
| `:attach_user_profile(L, Profile, ^St)` | @48e, @600, @308 |
| `:listen(L, ^St)` | server @49a, @1af |
| `:set_waiting_time(L, off \| N, ^St)` | server accept @36e, @31b; N = T/61+1, below 6: INFERENCE minutes, T in seconds |
| `:submit_read(L, Buffer, ^Request, ^St)` | server @37c, @562; requester @571 |
| `:wait(L, Request, [{_, ^St} \| _])` | @38e, @583: St **995 is a timeout** (requester check_lia_message @72f gives `receive_timeout`) |
| `:convert(Buffer, ^String, ^Bytes, ^Event, ^Group, ^St, ^Z)` | @39f, @585, @58c. Event `connected`, `read_additional_completion` (the data is there) or `disconnected`; Z must be 0, meaning UNKNOWN |
| `:connect(L, Profile, Name, ^Group, _, ^St)` | requester @610 |
| `:write_data(L, Buffer, Group, ^Request, ^St)`, then `wait/3` | server @642, requester @32f, replier @1ff |
| `:grant_network_group(L, L2, Group, ^St)` | server @729: the server's listener gives the group to the replier's |
| `:consult_group_member(L, Group, ^Members, _)` | server @6b6, then `:consult_network_address(#network_address_table, Members, [Addr])` @6bf |
| `:disconnect(L, Group, ^St)`, `:cancel_listen(L, all, ^St)`, `:close(L, ^St)` | @426, @7a8, @82b |

`Group`'s class is **`network_group`** (HELD: replier `socket_type/2` @2a3).
`:network_type(#network_node_name, Node, ^Type)` gives `lia` or `tcpip`, and
fails for a node nobody knows ("Unknown FEP node name.", requester @6e3).

### 5.2 The simple interface (GRAPE, gog, kappa2: source)

- `:spawn(#net_spawn_user, Node, Process, ^Line, nil, ^Message, ^Status)`:
  start `Process` (a class name or a number) at `Node`. `Status` is `success`,
  `invalid_user`, ... `Line` is an `nline`.
- The class started has `nature as_server_program`; its `goal/1` calls
  `:convert_con_req(Obj, ^Node, ^Type, ^User, _, _)` (Type 1 a PSI, 0 a VAX:
  output.talk's comment), `:give_answer(Obj, success | invalid_user, nil)`,
  `:get_line(Obj, ^Line)`.
- `:send(Line, Buffer)`, `:receive(Line, Buffer)`, `:free(Line)`.

## 6. The services

**Talk** (TM-401 PDF p9 (folio 8), read on the image; IPSJ 36239 p7,
SCREENSHOT):

1. The partner is chosen from a list of the users logged in now in a
   composite network.
2. The request may carry a short comment.
3. The side asked accepts or refuses.
4. One's own input and the partner's output are in separate windows. Headers
   `TALK INPUT` / `TO i3psi7 :: reiko` and `TALK OUTPUT` / `FROM i3psi7 ::
   reiko`; the input window has `BYE` and `MODE` at its foot.
5. Sending is by character, by word or by line, **at first by word**.

**Others**: mail and bulletin board, the file manipulator's remote access
(over the remote object mechanism, TR-283), remote screen display, remote
print, NETCP to VAX. Their protocols are not printed, except ROAM's message
(TR-283 PDF p20-21). Not recreated here (§8).

**The lia login of PIMOS.** `e-network.tex`: add the FEP's
`pimos_remote_login_server` at process 40 to `mylia.dat` and restart. PIMOS
asks its FEP for the service named in `pimos.conf`, `{FEP,lia,NODE}`
(login.kl1 957-993), and prints `LIA    LOGIN SERVICE STARTS ***`. The user
gives the FEP's node name to the requester on another PSI. From there the
exchange is that of `fep_services.md` §6.5, over a group instead of a port.

## 7. The recreation (2026-12-27)

    python3 -I psi/lianet.py talk --png DIR           two PSIs talk
    python3 psi/lianet.py login ~/pim-checkpoints/slim.pkl --png DIR
                                                      SIMPOS logs in to PIMOS by lia
    python3 -I psi/lianet.py replay psi/lianet_tapes/login.json
    python3 -I psi/test_lianet.py                     the tests

`slim.pkl` is the public release image (`MULTICORE.md` "Quick path").

### 7.1 What is held and what is not

| Part | Grade |
|---|---|
| The login: requester, server, replier, the FEP's front end, the remote FEP and its spawn client (`pimfep`) | **HELD**, run as compiled |
| PIMOS, its login service (`login.kl1`) | **HELD**, on ref/native |
| `pimos.conf`'s second service, `{0,lia,0}` for `{0,tcpip,0}` | OURS edit; the form is HELD |
| Selectors, argument orders and events of the listener, the line and the spawn packets | HELD-CALLER (§5) |
| Their bodies, the statuses other than 0 and 995 | OURS |
| node, socket, cable, plug; manager, LIB handler, timer; network message, LIA command | names and roles PRINTED (4D-9), code OURS |
| Talk | RECONSTRUCTED-FROM-MANUAL (§6); who starts what INFERENCE from GRAPE's talk |
| The frame, the acknowledgements, the time limits, the two spawn packets' layouts | OURS |
| The medium (`psi/lia.py`), its turns and its clock | OURS |

The classes are in `psi/standin/`: `network_subsystem`, `network_message`,
`network_manager`, `lib_handler`, `network_timer`, `lia_command`,
`network_node`, `network_socket`, `network_cable`, `network_plug`,
`network_group`, `network_listener`, `user_process_profile`,
`network_address_table`, `nline`, `net_spawn_user`, `as_server_program`,
`network_spawn_server`, `connection_request_packet_v1`,
`connection_reply_packet_v1`, `access_status`, and for Talk `talk`, `as_talk`, `talk_input`, `talk_output`,
`talk_input_window`, `talk_buttons`, `talk_session`, `login_user_server`. The four objects of
4D-9 carry the prefix `network_` (OURS): ASTRON has a class `node`.

`network_subsystem is_installed/1` still fails until `initiate/1` has run,
so a PSI that is not on a net is as it was. `kl0.py` is unchanged.

### 7.2 The frame and the protocol (OURS)

Eleven 16-bit words, high byte first, then at most 1400 bytes of data:

| Word | |
|---|---|
| 0-1, 2-3 | the process addresses, to and from |
| 4 | kind: 1 call, 2 accepted, 3 refused, 4 the call waits, 5 data, 6 prepare, 7 datagram, 8 acknowledge, 9 disconnect, 10 commit, 11 abort |
| 5 | 1: more of the message follows |
| 6, 7 | circuit numbers, the receiver's and the sender's |
| 8, 9 | sequence number; the last one received |
| 10 | length of the data in bytes |

- Kinds 5, 6, 9, 10 and 11 are numbered and sent one at a time. One without
  its 8 is sent again after 5 ticks (seconds) and given up after 5 times.
- A message longer than a packet is cut, and joined at the other end.
- A group with several members uses **prepare**, then **commit** when all
  have acknowledged, or **abort**: all may read the message or none. As in
  any two-phase commit, a member lost after the commit began is the
  exception.
- One `listen` takes one connection; later calls wait. INFERENCE: the held
  server sends `listen/2` again for each login (@1af).
- A datagram is one packet, not acknowledged; a longer one is refused.

### 7.3 The medium (OURS)

`psi/lia.py` is a TCP server on 127.0.0.1. It reads a frame's two addresses,
carries the frame to the host at that place and joins networks by the bridges
it is given; it can lose or repeat frames for the tests. PSIs may be threads
of one process or processes of their own (`lianet.py host`). One host runs at
a time, so a run is repeatable. The clock moves only when nothing else can.

### 7.4 What the login showed

- The held lia clauses ran as they are, at the first attempt, once the
  classes of §5 existed. They name the caller's node from its address.
- PIMOS makes the shell's window **on the user's own PSI**: the FEP starts
  `pimfep##remote_pimfep_invoker` there through `net_spawn_user` and passes
  its own process name as `spawn/7`'s fifth argument, for the call back.
- **`pimfep`'s own `net_spawn_user` always asks for `tcpip`** (@3d), even after
  a lia login. So on a PSI with LIA-net alone this version (compiled 1993)
  would not open the window. Here `nline` carries it over the LIA net
  whatever the type says: OURS.
- A front end that ends waits for its child processes with a timed wait. So
  `alarm_watch wait/1` now waits on a PSI with a network, and `process
  children/2` leaves out children that have ended.

### 7.5 Screens

`simpos/screens/lianet_talk_1_partners.png`, `_2_calling`, `_3_request`,
`_4_caller`, `_5_partner`, `_6_caller_after_bye`, `_7_partner_after_bye`;
`lianet_login_1_shell.png`, `lianet_login_2_cn.png`.

## 8. Not done

- Mail, bulletin board, remote file access (ROAM), remote print, remote
  screen display, NETCP. The spawn server and the line carry them when they
  are rebuilt.
- GRAPE's own talk (HELD source) has not been run on this net: its classes
  need its line in the spawn table and its window classes.
- `site_names/2`, `site_psi_names/3` and `hello/4` (CIL).
- Priority data (TM-401 PDF p6), named with no interface.
- The system menu has no TALK entry: `login.com` as held has none. The demo
  starts the class `talk` at the boot.
- The Bluespec FEP emulator has the sockets of TCP/IP (`network.md` §2), not a
  login service, lia's or tcpip's.
