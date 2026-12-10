# GRAPE (fuzclust): the seventh SIMPOS-only application (2026-12-09)

GRAPE, knowledge acquisition support groupware with a fuzzy clustering
tool (IFS No.29, `solver-prover/simpos/fuzclust.tar.Z`, 1992), helps a
group set a problem, pick its participants and elicit, compare and
cluster their knowledge (AHP, fuzzy matrices, trees). It runs on
SIMPOS 7.1 on PSI-II. README 2: "While this can be run without network,
you need to connect PSI with Ethernet with TCP/IP to use the groupware
functions."

- Code: `psi/fuzclust.py` (compile, install, run, report); the stand-ins
  in `psi/standin/`.
- Test: `psi/test_fuzclust.py`; injections
  `tools/injections/fuzclust.json`.
- The archive is read in memory only. Nothing from it is in the
  repository; the test pins ASCII fragments and counts.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-NO-ORACLE from README 5's start ("GRAPE system" in the system
menu) through the problem setting and the choice of participants. With
the owner's OURS datagram loopback (2026-12-10, open item 1 option (b)):
the 単数 (single) route STOPS at its first send, to an empty party; the
one-PSI party (複数 with this node) starts the participant, which gets
the problem through the loopback, opens its window and STOPS when a
window drawn on before it has a superior is given one.**

- **Compile.** Every source under src/ (INSTALL 2.2 "Catalogue> *.*")
  goes into package user: 79 classes. Nothing is dropped, failed or
  replaced. Nine slots have an initial value that is not a constant:
  each is refused and left 0 (espc's rule). None is on the route.
- **Install** (INSTALL 2, HELD):
  - The fonts grape.font, grape_16.font and grape_28.font, and
    grape.icon, are placed in >sys>font.
  - The held .font files have the 32-bit layout that psi/kanji_font.py
    already decodes (gap G9). The device model reads f822, so
    `fuzclust.f822_of` converts each one. OURS: the layout only; every
    record and dot is the held file's, and あ and 亜 read the same as
    kanji_font's decoder (test_f822_of).
  - The menu item `{ "GRAPE system", grape_system }` and the define
    `"me"` are install/login.com's (HELD lines, OURS places).
  - The TCP/IP ports (2.3): not done.
- **The session** (`psi/fuzclust.py run`, screens below):
  1. "GRAPE system". The initiator asks network_login_user for the
     users logged in. With no network the list is empty, so the
     "cordinator" menu (a standard_scrolling_menu) holds "me" alone
     (init.ctl:40-42).
  2. "me". This node is the coordinator, so the environment getter
     runs here (init.ctl:48-51). It opens the message window and the
     problem menu: 新規 (new), 更新 (renew), 終了 (exit). The windows
     use grape_16.font, loaded in grape_font's class slots.
  3. 新規. The problem window (a pmacs_window in word-processor mode)
     asks for the problem.
  4. A problem typed: "lunch" (OURS text).
  5. The participant menu 参加者決定 (the held `mato`, an on/off
     menu): 単数 (single), then 実行 (do it).
- **The stop before the loopback (2026-12-09).** `simpos: send
  simpos##ndatagram:get_dgm_port/3 (class class not loaded)`, at
  user##ndatagram_debug @1c under grape_port and ctl_sender. GRAPE opens
  datagram ports even for one participant: the coordinator talks to its
  own node through the network.
  - ndatagram and sdatagram are SIMPOS network classes. None is held or
    printed.
  - README 5's notes say the TCP/IP port is occupied and that the network
    sometimes needs a reset. So the real system did use the network
    here, even for one participant.

## The loopback and the two routes (2026-12-10)

The owner chose option (b) (2026-12-09): an OURS loopback stand-in
for the datagram classes. A datagram sent to an address is delivered to
the port of that address on this same PSI.
- `psi/standin/sdatagram.esp` and `ndatagram.esp` (package simpos). The
  selectors and the sixteen slot names are USAGE (portslot.grape:49-105,
  ctl.grape, rcver.grape, sender.grape). Every body is OURS: one
  mailbox (a simpos stream) per address; a datagram is a copy of the
  buffer's send data, with its size in bytes and the sender's address.
  receive_dgm/4 waits on its own address's mailbox.
- `network_listener_buffer.esp`: data_buffer/2, set_send_data_size/2 and
  convert/7 (INFERENCE: the buffer string First elements of Second
  bits; the sizes in bytes, from GRAPE's `Count*2` and `R_size/2`), and
  the OURS send_data/3 and set_received_data/3 the loopback uses.

**Route 1, 単数 (`psi/fuzclust.py run`).** The held decide_par.ctl:35-36
gives 単数 the party `[]` and `network` `single` (the slot is never read
again). The coordinator's control ports open through the loopback
(`psi::ctlsender`, `psi::ctlrcver`), invoke_party starts no participant
(ctl.grape:82-95), and the first send to the party is a send to `[]`
(ctl.grape:294-305). ndatagram_debug's list clause does not take `[]`
(portslot.grape:95-98), so it is sdatagram's.
- **The stop.** `simpos: send user##ndatagram_debug:sdatagram_empty_
  destination_unwitnessed/1`, at simpos##sdatagram @6b under
  grape_system. What sdatagram did with `[]` is UNKNOWN, so the
  loopback refuses it loudly. Doing nothing would not help: no
  participant exists, and controll/3 would loop under its `repeat`.
- **Finding.** In the held code 単数 starts no participant, so it is not
  the one-user route. The one-PSI route is 複数 with this node's own item.

**Route 2, 複数 with this node (`psi/fuzclust.py run --route self`).**
After 複数 and 実行, the participant menu (a multiple_select_scrolling_
menu) lists this node ("psi :", set_menu_user/4's `[]` clause). The
session turns it on and picks 実行: the party is `["psi"]`.
1. The coordinator starts my_participant in a process on this PSI
   (ctl.grape:82-90, no net_spawn). That process starts the cliant,
   syncronizer, data_mnger and receiver.
2. Four ports open: `psi::ctlsender`, `psi::ctlrcver`, `psi::sender`,
   `psi::rcver`.
3. The participant reports "init" to the coordinator. The coordinator
   sends the party, the problem ("lunch") and `command(get_object)`.
   The receiver decodes each one and puts it on the cliant's message
   port (GRAPE's msgport over a stream_set).
4. The cliant opens its main window. The wait message
   (しばらくお待ちください!!) is drawn.
- **The stop.** `simpos: send simpos##standard_io_window:not_stood_in/2`
  (set_superior_of_a_drawn_window), at standard_io_window @23a under
  cliant. main_window's title window (window.net:95-105) is drawn on
  in its slot initialiser, before it has a superior. The stand-in
  therefore draws it as a top window (the small window at the top left
  of fuzclust_9). window.net:51 then gives it the labeled superior
  window. Moving a drawn window's graphics into a superior is not stood
  in; standard_io_window moves only text (its inferior form).

## Classes and rules added (labels)

Stand-in classes (`psi/standin/`, package simpos):

| class | label | basis |
|---|---|---|
| network_login_user | login_user_list/3 INFERENCE (USAGE; the empty list OURS: one PSI, no network) | init.ctl:31-46, decide_par.ctl:121, send.mes:102 |
| standard_scrolling_menu | INFERENCE (composition: essential_scrolling_menu) | init.ctl:33-37; IPSJ 122601 §4.1 names it (PRINTED) |
| multiple_select_scrolling_menu | INFERENCE (composition: essential_scrolling_menu); item_clicked/3 the multiple-select policy INFERENCE (2026-12-10: pick_up toggles, do_it gives the ids on, abort gives `abort`); enable_menu_help_click/1, set_help_font/2 INFERENCE (nothing) | g_menu_par.ctl:52-66, decide_par.ctl:38-147, cliant.grape:354 |
| sdatagram, ndatagram | OURS (the loopback, owner decision 2026-12-09; selectors and slots USAGE); send_dgm/3 to `[]` UNKNOWN (refused) | portslot.grape:49-105, ctl.grape, rcver.grape |
| labeled_superior_window | INFERENCE (composition: as standard_superior_window) | window.net:83-91 |
| standard_temporary_window | INFERENCE (composition: essential_window's natures on temporary_window) | window.net:66-70, matrix.clu:32-36 |

Methods and rules:
- essential_scrolling_menu read/2: the item_id of the next item chosen.
  INFERENCE (USAGE decide_pro.ctl:21-24; standard_menu's body).
- basic_window set_border_width/2 (and the border_width slot behind the
  insets): RECONSTRUCTED-FROM-MANUAL (TM-125 p15, default 2 dots).
  standard_io_window set_border_width/2: the same, handed to its
  inferior form.
- standard_io_window putf/3 and putf/2: the formatted text at the cursor,
  as pmacs_window's. INFERENCE (USAGE decide_pro.ctl:17-19).
- standard_editor word_processor_mode/2: the mode is kept and changes
  nothing. INFERENCE (the held comment "warpro-mode on(0),off(1)"; the
  body OURS).
- network_listener_buffer data_buffer/2, set_send_data_size/2, convert/7
  INFERENCE; send_data/3, set_received_data/3 OURS (2026-12-10).
- stream_set get/2 (GRAPE's msgport): INTERPOLATED from the printed
  stream get/2. The process is hooked on every stream's waiting queue
  and suspended once. When it resumes it leaves the other queues
  (waiting_queue remove_frame/2, OURS) and takes the object.
- basic_window: the create option size(ch(C), ch(R)) is C characters by
  R lines of the window's font (TM-125 p14 PRINTED-INTERFACE). The
  sizes in dots are worked out when the window is sized, so a later
  font(F) option counts; rows are Ch+2 high, as in a menu (OURS).
- as_menu item_at/4: item_clicked/3's hit test, made its own method
  (OURS, behaviour unchanged).
- as_graphics background/2 (`black|white`): when the colour changes,
  the inside is inverted. INFERENCE (USAGE window.net:132-135; the
  inversion OURS).
- kl0: a slot's initialisation runs on a sub-machine, which now shares
  the machine's screen device (`share_device`, OURS). grape_font's class
  slots `font := F :- :create(#font, ...)` load their fonts there, and
  the ids must be the main screen's (test_slot_font_on_screen). Before,
  the first glyph drawn in them failed (winfb BADFONT).

## Open decisions

1. **The datagram ports.** DECIDED 2026-12-09, option (b): the OURS
   loopback, carried out 2026-12-10 (above).
2. **A drawn window given a superior** (route 2's stop). The title
   window is drawn on, then put in a superior. Options:
   - (a) stop here;
   - (b) standard_io_window keeps what a window not yet shown has drawn
     and draws it again in its inferior form (OURS, as it already does
     for text).

## Screens

`docs/simpos/screens/fuzclust_N_*.png` (`psi/fuzclust.py run --png DIR`):
1. `fuzclust_1_menu`: the system menu with "GRAPE system";
2. `fuzclust_2_grape`: the cordinator menu, "me";
3. `fuzclust_3_me`: the message window and the problem menu;
4. `fuzclust_4_new`: 新規, the problem window's question;
5. `fuzclust_5_problem`: the participant menu;
6. `fuzclust_6_single`: 単数 and 実行; the windows taken down, the stop.

Route 2 (`--route self`; its first five screens are 1-5):
7. `fuzclust_7_multi`: 複数 and 実行, the participant menu with "psi :";
8. `fuzclust_8_own`: "psi :" turned on (drawn reversed);
9. `fuzclust_9_do_it`: 実行; the participant's wait window, and the
   title window drawn as a top window at the top left (the stop).

The message window's own text is in the default font where it was set
to grape_16 before the window had an inner form. That is OURS look and
was not changed here.

## Injections

`tools/injections/fuzclust.json`, OBSERVED 2026-12-10 (`python3
tools/inject_run.py tools/injections/fuzclust.json`), each caught as
listed there (S = test_route, R = test_self_route):

| injection | caught by |
|---|---|
| login_user_list_missing | test_login_user_list, S, R |
| font_not_converted | test_slot_font_on_screen, S, R |
| sub_machine_own_device | test_slot_font_on_screen, S, R |
| border_width_missing | S, R |
| io_putf_missing | S, R |
| scrolling_menu_read_missing | S, R |
| word_processor_mode_missing | S, R |
| loopback_sender_dropped | test_loopback, S, R |
| loopback_any_mailbox | S, R |
| loopback_size_not_kept | test_loopback, R |
| empty_destination_silent | S |
| stream_set_get_missing | R |
| multi_select_do_it_empty | R |
| size_in_characters_ignored | R |
| background_missing | R |
| help_font_missing | R |

Not proven: waiting_queue remove_frame/2. Planted as a no-op, no test
failed; neither route resumes a process through a stale hook.
