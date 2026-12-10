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
menu) through the problem setting and the choice of participants, then
STOP at GRAPE's first datagram port (`ndatagram`, the network, not
stood in).**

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
- **The stop.** `simpos: send simpos##ndatagram:get_dgm_port/3 (class
  class not loaded)`, at user##ndatagram_debug @1c under grape_port and
  ctl_sender. GRAPE's sender opens a datagram port even for a single
  participant: the coordinator talks to its own node through the
  network.
  - ndatagram and sdatagram are SIMPOS network classes. None is held,
    printed or stood in (the network stand-ins answer only node names).
  - README 5's notes say the TCP/IP port is occupied and that the network
    sometimes needs a reset. So the real system did use the network
    here, even for one participant.

## Classes and rules added (labels)

Stand-in classes (`psi/standin/`, package simpos):

| class | label | basis |
|---|---|---|
| network_login_user | login_user_list/3 INFERENCE (USAGE; the empty list OURS: one PSI, no network) | init.ctl:31-46, decide_par.ctl:121, send.mes:102 |
| standard_scrolling_menu | INFERENCE (composition: essential_scrolling_menu) | init.ctl:33-37; IPSJ 122601 §4.1 names it (PRINTED) |
| multiple_select_scrolling_menu | INFERENCE (composition: essential_scrolling_menu; one item chosen, OURS); enable_menu_help_click/1 INFERENCE (nothing) | g_menu_par.ctl:52-66 |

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
- kl0: a slot's initialisation runs on a sub-machine, which now shares
  the machine's screen device (`share_device`, OURS). grape_font's class
  slots `font := F :- :create(#font, ...)` load their fonts there, and
  the ids must be the main screen's (test_slot_font_on_screen). Before,
  the first glyph drawn in them failed (winfb BADFONT).

## Open decisions

1. **The datagram ports.** GRAPE's coordinator sends through
   `ndatagram` (get_dgm_port/3, ...) and `sdatagram` even with one
   participant. No source for them is held. Options:
   - (a) stop here, as now;
   - (b) an OURS loopback stand-in (a port that delivers a node's
     datagrams back to its own receivers), so that the single-user
     route runs on into the knowledge acquisition tools. That is not
     SIMPOS code, so the network behaviour would be OURS.

## Screens

`docs/simpos/screens/fuzclust_N_*.png` (`psi/fuzclust.py run --png DIR`):
1. `fuzclust_1_menu`: the system menu with "GRAPE system";
2. `fuzclust_2_grape`: the cordinator menu, "me";
3. `fuzclust_3_me`: the message window and the problem menu;
4. `fuzclust_4_new`: 新規, the problem window's question;
5. `fuzclust_5_problem`: the participant menu;
6. `fuzclust_6_single`: 単数 and 実行; the windows taken down, the stop.

The message window's own text is in the default font where it was set
to grape_16 before the window had an inner form. That is OURS look and
was not changed here.

## Injections

`tools/injections/fuzclust.json`, OBSERVED 2026-12-09 (`python3
tools/inject_run.py tools/injections/fuzclust.json`), each caught as
listed there:

| injection | caught by |
|---|---|
| login_user_list_missing | test_login_user_list, test_route |
| font_not_converted | test_slot_font_on_screen, test_route |
| sub_machine_own_device | test_slot_font_on_screen, test_route |
| border_width_missing | test_route |
| io_putf_missing | test_route |
| scrolling_menu_read_missing | test_route |
| word_processor_mode_missing | test_route |
